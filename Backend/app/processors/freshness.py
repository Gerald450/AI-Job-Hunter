"""Re-check open apply URLs and mark a role closed when the ATS says it is gone."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Iterable

from database.jobmodel import JobModel
from fetchers.base import JobDescription
from fetchers.exceptions import FetchError, JobGone
from fetchers.router import FetcherRouter
from processors.age import datetime_to_age_string
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

# Career-page HTML is too noisy to treat a 404 as "the ATS closed this role".
ATS_SOURCES = frozenset(
    {"greenhouse", "lever", "ashby", "workday", "smartrecruiters"}
)

FetchFn = Callable[[str], Awaitable[JobDescription]]


def ats_we_can_check(url: str) -> bool:
    """True when the URL belongs to an ATS whose 404 means the posting is gone."""
    try:
        source = FetcherRouter().detect_source(url)
    except FetchError:
        return False
    return source in ATS_SOURCES


def record_posting_check(job: Any, result: JobDescription | BaseException) -> str:
    """Apply one ATS reply to ``job``.

    Returns ``closed``, ``updated``, ``open``, or ``unknown``.
    """
    if isinstance(result, JobGone):
        job.closed = True
        job.updated_at = datetime.now(timezone.utc)
        return "closed"
    if isinstance(result, Exception):
        return "unknown"
    changed = False
    if getattr(job, "posted_at", None) is None and result.posted_at is not None:
        job.posted_at = result.posted_at
        job.age = datetime_to_age_string(result.posted_at)
        changed = True
    description = (result.description or "").strip()
    if description and not (getattr(job, "description", None) or "").strip():
        job.description = description
        changed = True
    if changed:
        job.updated_at = datetime.now(timezone.utc)
        return "updated"
    return "open"


def open_jobs_to_check(
    db: Session,
    *,
    skip_ids: Iterable[uuid.UUID] | None = None,
) -> list[JobModel]:
    """Open, active rows whose apply URL we can ask an ATS about."""
    skipped = {job_id for job_id in (skip_ids or ())}
    rows = (
        db.query(JobModel)
        .filter(
            JobModel.closed.is_(False),
            JobModel.is_active.is_(True),
        )
        .all()
    )
    chosen: list[JobModel] = []
    for job in rows:
        if job.id in skipped:
            continue
        url = (job.apply_url or "").strip()
        if url and ats_we_can_check(url):
            chosen.append(job)
    return chosen


async def refresh_open_postings(
    db: Session,
    *,
    skip_ids: Iterable[uuid.UUID] | None = None,
    limit: int | None = None,
    fetch: FetchFn | None = None,
) -> dict[str, int]:
    """Re-fetch open roles. A gone posting is marked closed. Other errors are not."""
    jobs = open_jobs_to_check(db, skip_ids=skip_ids)
    if limit is not None:
        jobs = jobs[:limit]

    fetcher = fetch
    client_cm = None
    if fetcher is None:
        import httpx

        from fetchers.base import DEFAULT_HEADERS, DEFAULT_TIMEOUT

        client_cm = httpx.AsyncClient(
            timeout=DEFAULT_TIMEOUT,
            follow_redirects=True,
            headers=DEFAULT_HEADERS,
        )
        client = await client_cm.__aenter__()
        router = FetcherRouter(client=client)

        async def _fetch(url: str) -> JobDescription:
            return await router.fetch(url)

        fetcher = _fetch

    checked = closed = updated = unknown = 0
    try:
        for job in jobs:
            url = (job.apply_url or "").strip()
            checked += 1
            try:
                result: JobDescription | BaseException = await fetcher(url)
            except Exception as exc:  # noqa: BLE001
                result = exc
            outcome = record_posting_check(job, result)
            if outcome == "closed":
                closed += 1
                logger.info("Posting closed company=%s url=%s", job.company, url)
            elif outcome == "updated":
                updated += 1
            elif outcome == "unknown":
                unknown += 1
            if checked % 25 == 0:
                db.commit()
                logger.info(
                    "Posting check progress checked=%s closed=%s updated=%s unknown=%s",
                    checked,
                    closed,
                    updated,
                    unknown,
                )
        db.commit()
    finally:
        if client_cm is not None:
            await client_cm.__aexit__(None, None, None)

    logger.info(
        "Posting check complete checked=%s closed=%s updated=%s unknown=%s",
        checked,
        closed,
        updated,
        unknown,
    )
    return {
        "checked": checked,
        "closed": closed,
        "updated": updated,
        "unknown": unknown,
    }
