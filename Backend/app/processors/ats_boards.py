"""Which application boards are worth adapter time.

The extension logs a fill from the summary panel. This module keeps the
rate, and only returns boards that already appear on the Applied list.
"""

from __future__ import annotations

from typing import Any

# Adapter ids match chrome-extension/src/types AtsProvider, minus "unknown".
BOARD_LABELS: dict[str, str] = {
    "greenhouse": "Greenhouse",
    "lever": "Lever",
    "ashby": "Ashby",
    "workable": "Workable",
    "workday": "Workday",
    "smartrecruiters": "SmartRecruiters",
    "icims": "iCIMS",
    "oracle": "Oracle",
    "taleo": "Taleo",
    "successfactors": "SuccessFactors",
    "jobvite": "Jobvite",
    "teamtailor": "Teamtailor",
    "bamboohr": "BambooHR",
    "recruitee": "Recruitee",
    "lifeattiktok": "Life at TikTok",
}

# Longer needles first so "myworkdayjobs.com" wins over a shorter "workday".
_URL_NEEDLES: tuple[tuple[str, str], ...] = (
    ("greenhouse.io", "greenhouse"),
    ("gh_jid=", "greenhouse"),
    ("lever.co", "lever"),
    ("ashbyhq.com", "ashby"),
    ("jobs.ashby.com", "ashby"),
    ("workable.com", "workable"),
    ("myworkdayjobs.com", "workday"),
    ("workdayjobs.com", "workday"),
    ("smartrecruiters.com", "smartrecruiters"),
    ("icims.com", "icims"),
    ("oraclecloud.com", "oracle"),
    ("taleo.net", "taleo"),
    ("successfactors.", "successfactors"),
    ("jobvite.com", "jobvite"),
    ("teamtailor.com", "teamtailor"),
    ("bamboohr.com", "bamboohr"),
    ("recruitee.com", "recruitee"),
    ("lifeattiktok.com", "lifeattiktok"),
)


def board_key(
    apply_url: str | None = None,
    ats: str | None = None,
    source: str | None = None,
) -> str | None:
    """Known adapter id for a job or a logged fill. None when it is not a board."""
    for raw in (ats, source):
        key = (raw or "").strip().lower()
        if key in BOARD_LABELS:
            return key
    url = (apply_url or "").lower()
    for needle, key in _URL_NEEDLES:
        if needle in url:
            return key
    return None


def completion_pct(filled: int, unresolved: int) -> int | None:
    total = filled + unresolved
    if total <= 0:
        return None
    return round(100 * filled / total)


def record_run(db: Any, *, ats: str, filled: int, unresolved: int, page_url: str) -> None:
    """Store one summary-panel result. Unknown pages are kept, other ids are not."""
    from datetime import datetime, timezone
    import uuid

    from database.autofillmodel import AutofillRunModel

    key = (ats or "").strip().lower()
    if key not in BOARD_LABELS and key != "unknown":
        raise ValueError(f"Unknown board: {ats}")
    if filled < 0 or unresolved < 0 or filled + unresolved <= 0:
        raise ValueError("A fill needs at least one field")
    db.add(
        AutofillRunModel(
            id=uuid.uuid4(),
            ats=key,
            filled=filled,
            unresolved=unresolved,
            page_url=(page_url or "")[:2000],
            created_at=datetime.now(timezone.utc),
        )
    )
    db.commit()


def applied_board_report(db: Any) -> list[dict[str, Any]]:
    """Completion rates for boards that show up on the Applied list."""
    from database.autofillmodel import AutofillRunModel
    from database.crud import get_jobs
    from sqlalchemy import func

    jobs, _total = get_jobs(db, applied=True, limit=2000, offset=0)
    counts: dict[str, int] = {}
    for job in jobs:
        key = board_key(
            getattr(job, "apply_url", None),
            getattr(job, "ats", None),
            getattr(job, "source", None),
        )
        if key:
            counts[key] = counts.get(key, 0) + 1

    grouped = (
        db.query(
            AutofillRunModel.ats,
            func.count(AutofillRunModel.id),
            func.coalesce(func.sum(AutofillRunModel.filled), 0),
            func.coalesce(func.sum(AutofillRunModel.unresolved), 0),
        )
        .group_by(AutofillRunModel.ats)
        .all()
    )
    runs = {
        ats: (int(count), int(filled), int(unresolved))
        for ats, count, filled, unresolved in grouped
    }
    return boards_for_applied(counts, runs)


def boards_for_applied(
    applied_counts: dict[str, int],
    runs: dict[str, tuple[int, int, int]],
) -> list[dict[str, Any]]:
    """Rates for boards on the Applied list.

    ``runs`` maps an adapter id to ``(run_count, filled, unresolved)``.
    A logged board with no applied jobs is left out.
    """
    rows: list[dict[str, Any]] = []
    for ats, applied_jobs in applied_counts.items():
        label = BOARD_LABELS.get(ats)
        if label is None or applied_jobs <= 0:
            continue
        run_count, filled, unresolved = runs.get(ats, (0, 0, 0))
        rows.append(
            {
                "ats": ats,
                "label": label,
                "applied_jobs": applied_jobs,
                "runs": run_count,
                "filled": filled,
                "unresolved": unresolved,
                "completion_pct": completion_pct(filled, unresolved),
            }
        )
    rows.sort(key=lambda row: (-row["applied_jobs"], row["label"]))
    return rows
