"""Morning queue: the short list the homepage opens on.

A job is on the list when it was posted in the last few days (hour or day
strings only), its role family is one you track, and you have not applied,
saved, or flagged it. Explicit "does not sponsor" stays off. Unknown and
Recent Sponsor stay on.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from config import load_filters, load_role_families
from processors.age import age_to_hours, hours_since
from processors.company_filter import is_excluded_company
from processors.experience import load_max_years_experience
from sponsorship.h1b import find_recent_sponsor

GROQ_QUEUE_MESSAGE = (
    "Analysis runs on Today's list: posted in the last 7 days, "
    "in a role family you want, and not yet applied."
)

_DEFAULT_QUEUE_DAYS = 7


def load_queue_max_days() -> int:
    cfg = load_filters()
    raw = cfg.get("queue_max_age_days", _DEFAULT_QUEUE_DAYS)
    try:
        days = int(raw)
    except (TypeError, ValueError):
        return _DEFAULT_QUEUE_DAYS
    return days if days > 0 else _DEFAULT_QUEUE_DAYS


def load_queue_role_families() -> frozenset[str]:
    """Families that belong on the morning list. Empty config keeps every family."""
    cfg = load_filters()
    raw = cfg.get("queue_role_families")
    if not isinstance(raw, list) or not raw:
        return frozenset(load_role_families())
    return frozenset(str(name).strip() for name in raw if str(name).strip())


def recent_posting_hours(
    age: str | None,
    *,
    posted_at: Any = None,
    max_days: int | None = None,
) -> int | None:
    """Hours for a posting inside the morning window.

    A real ``posted_at`` wins over the age string. Month, year, and week
    strings stay on All Jobs, including ``0y``.
    """
    limit_days = load_queue_max_days() if max_days is None else max_days
    if isinstance(posted_at, datetime):
        hours = hours_since(posted_at)
        if hours > limit_days * 24:
            return None
        return hours

    text = (age or "").strip()
    hours = age_to_hours(text)
    if hours is None:
        return None
    unit = "".join(ch for ch in text if ch.isalpha()).lower()
    if unit.startswith("mo") or unit.startswith("y") or unit.startswith("w"):
        return None
    if not (unit.startswith("h") or unit.startswith("d")):
        return None
    if hours > limit_days * 24:
        return None
    return hours


def sponsorship_queue_rank(job: Any) -> int:
    """0 Sponsors!, 1 Recent Sponsor, 2 Unknown. Explicit refusals sort last."""
    if getattr(job, "sponsorship_available", None) is True:
        return 0
    if getattr(job, "no_sponsorship", False) is True:
        return 3
    if getattr(job, "sponsorship_available", None) is False:
        return 3
    if find_recent_sponsor(getattr(job, "company", None)):
        return 1
    return 2


def morning_queue_sort_key(job: Any) -> tuple:
    hours = recent_posting_hours(
        getattr(job, "age", None),
        posted_at=getattr(job, "posted_at", None),
    )
    if hours is None:
        hours = 10**9
    company = (getattr(job, "company", "") or "").lower()
    role = (getattr(job, "role", "") or "").lower()
    return (hours, sponsorship_queue_rank(job), company, role)


def _looks_like_internship(role: str | None) -> bool:
    return "intern" in (role or "").lower()


def morning_queue_member(
    job: Any,
    *,
    families: frozenset[str] | None = None,
    max_days: int | None = None,
) -> bool:
    """True when this row belongs on Today's list and may be sent to Groq."""
    if getattr(job, "list_status", None) == "hidden":
        return False
    if getattr(job, "is_active", True) is False:
        return False
    if getattr(job, "applied", False) is True:
        return False
    if getattr(job, "saved", False) is True:
        return False
    if getattr(job, "flagged", False) is True:
        return False
    if getattr(job, "closed", False) is True:
        return False
    if getattr(job, "advanced_degree", False) is True:
        return False
    if getattr(job, "citizenship_required", False) is True:
        return False
    if getattr(job, "clearance_required", False) is True:
        return False
    if getattr(job, "no_sponsorship", False) is True:
        return False
    if getattr(job, "sponsorship_available", None) is False:
        return False
    if _looks_like_internship(getattr(job, "role", None)):
        return False
    if is_excluded_company(getattr(job, "company", "") or ""):
        return False

    years = getattr(job, "min_years_required", None)
    if years is not None and float(years) > load_max_years_experience():
        return False

    family = (getattr(job, "role_family", None) or "").strip()
    wanted = families if families is not None else load_queue_role_families()
    if family not in wanted:
        return False

    return (
        recent_posting_hours(
            getattr(job, "age", None),
            posted_at=getattr(job, "posted_at", None),
            max_days=max_days,
        )
        is not None
    )
