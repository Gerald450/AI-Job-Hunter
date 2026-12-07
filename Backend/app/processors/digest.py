"""Short digest of roles this ingest added to Today's list.

Applied and flagged rows are left out. The note is a macOS notification
plus a log line. An empty run stays quiet.
"""

from __future__ import annotations

import logging
import subprocess
from datetime import datetime
from typing import Any, Callable, Iterable

from processors.queue import morning_queue_member, morning_queue_sort_key
from sponsorship.h1b import find_recent_sponsor

logger = logging.getLogger(__name__)

NOTIFY_LIMIT = 4
NOTIFY_BODY_MAX = 240

NotifyFn = Callable[[str, str], None]


def sponsorship_label(job: Any) -> str:
    """Same three tags as the job card."""
    if getattr(job, "sponsorship_available", None) is True:
        return "Sponsors!"
    if find_recent_sponsor(getattr(job, "company", None)):
        return "Recent Sponsor"
    return "Unknown"


def digest_line(job: Any) -> str:
    company = (getattr(job, "company", None) or "").strip() or "Unknown"
    role = (getattr(job, "role", None) or "").strip() or "Role"
    return f"{company} — {role} ({sponsorship_label(job)})"


def select_digest_jobs(jobs: Iterable[Any]) -> list[Any]:
    """Queue members from this ingest. Applied and flagged stay off."""
    chosen = [
        job
        for job in jobs
        if getattr(job, "applied", False) is not True
        and getattr(job, "flagged", False) is not True
        and morning_queue_member(job)
    ]
    chosen.sort(key=morning_queue_sort_key)
    return chosen


def digest_title(count: int) -> str:
    noun = "role" if count == 1 else "roles"
    return f"{count} new {noun} on Today"


def digest_body(lines: list[str], *, limit: int = NOTIFY_LIMIT) -> str:
    shown = lines[:limit]
    extra = len(lines) - len(shown)
    body = " · ".join(shown)
    if extra:
        body = f"{body} · and {extra} more"
    if len(body) > NOTIFY_BODY_MAX:
        body = body[: NOTIFY_BODY_MAX - 1].rstrip() + "…"
    return body


def _applescript_string(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def notify_macos(title: str, body: str) -> None:
    """Post a Notification Center note. Failure is logged, not raised."""
    script = (
        "display notification "
        f"{_applescript_string(body)} with title {_applescript_string(title)} "
        'sound name "default"'
    )
    try:
        completed = subprocess.run(
            ["osascript", "-e", script],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        logger.warning("Queue digest notification failed: %s", exc)
        return
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        logger.warning("Queue digest notification failed: %s", detail or completed.returncode)


def deliver_queue_digest(
    jobs: Iterable[Any],
    *,
    notify: NotifyFn = notify_macos,
) -> str | None:
    """Notify and return the full digest. None when there is nothing new."""
    chosen = select_digest_jobs(jobs)
    if not chosen:
        return None
    lines = [digest_line(job) for job in chosen]
    title = digest_title(len(lines))
    notify(title, digest_body(lines))
    return title + "\n" + "\n".join(lines)


def load_inserted_jobs(db: Any, fingerprints: Iterable[str], since: datetime) -> list[Any]:
    """Rows this ingest inserted. Re-upserts keep their original created_at."""
    keys = [fp for fp in fingerprints if fp]
    if not keys:
        return []
    from database.jobmodel import JobModel

    return (
        db.query(JobModel)
        .filter(
            JobModel.fingerprint.in_(keys),
            JobModel.created_at >= since,
        )
        .all()
    )
