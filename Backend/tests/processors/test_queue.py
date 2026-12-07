"""Morning queue membership, age window, and Groq gate."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from matching.service import MatchingError, MatchingService
from processors.queue import (
    GROQ_QUEUE_MESSAGE,
    morning_queue_member,
    morning_queue_sort_key,
    recent_posting_hours,
)


def _job(**overrides):
    base = dict(
        company="Acme",
        role="Software Engineer",
        age="2d",
        role_family="software_engineering",
        applied=False,
        saved=False,
        flagged=False,
        closed=False,
        advanced_degree=False,
        citizenship_required=False,
        clearance_required=False,
        no_sponsorship=False,
        sponsorship_available=None,
        min_years_required=None,
        is_active=True,
        list_status=None,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def test_recent_posting_keeps_hours_and_days_inside_a_week():
    assert recent_posting_hours("3h") == 3
    assert recent_posting_hours("7d") == 7 * 24
    assert recent_posting_hours("8d") is None
    assert recent_posting_hours("1w") is None
    assert recent_posting_hours("1mo") is None
    assert recent_posting_hours("0y") is None
    assert recent_posting_hours("2y") is None
    assert recent_posting_hours("unknown") is None


def test_morning_queue_keeps_unknown_and_recent_sponsor():
    unknown = _job(company="Cursor", sponsorship_available=None)
    recent = _job(company="Stripe", sponsorship_available=None)
    explicit = _job(sponsorship_available=True)
    refusal = _job(no_sponsorship=True, sponsorship_available=False)
    assert morning_queue_member(unknown) is True
    assert morning_queue_member(recent) is True
    assert morning_queue_member(explicit) is True
    assert morning_queue_member(refusal) is False


def test_posted_at_overrides_a_stale_age_string():
    now = datetime.now(timezone.utc)
    recent = now - timedelta(days=2)
    old = now - timedelta(days=40)
    assert morning_queue_member(_job(age="3mo", posted_at=recent)) is True
    assert morning_queue_member(_job(age="1d", posted_at=old)) is False


def test_morning_queue_requires_family_and_skips_applied():
    assert morning_queue_member(_job(role_family=None)) is False
    assert morning_queue_member(_job(role_family="product_management")) is True
    assert morning_queue_member(_job(role_family="ai_ml")) is True
    assert morning_queue_member(_job(applied=True)) is False
    assert morning_queue_member(_job(saved=True)) is False
    assert morning_queue_member(_job(age="0y")) is False
    assert morning_queue_member(_job(role="Software Engineer Intern")) is False


def test_same_age_sorts_sponsors_then_recent_then_unknown():
    sponsors = _job(company="Zebra", sponsorship_available=True, age="1d")
    recent = _job(company="Stripe", sponsorship_available=None, age="1d")
    unknown = _job(company="Cursor", sponsorship_available=None, age="1d")
    ordered = sorted([unknown, recent, sponsors], key=morning_queue_sort_key)
    assert [job.company for job in ordered] == ["Zebra", "Stripe", "Cursor"]


def test_analyze_outside_the_queue_does_not_call_groq():
    service = MatchingService(llm=AsyncMock())
    service.ensure_resume_parsed = AsyncMock(return_value=SimpleNamespace(id="resume"))
    service._load_job = lambda _db, _job_id: _job(age="3mo", applied=True)

    with pytest.raises(MatchingError, match="Today's list"):
        asyncio.run(
            service.analyze_job(
                None,
                job_id=uuid.uuid4(),
                resume_id="resume_test",
            )
        )

    service._llm.analyze_resume.assert_not_called()
    assert "7 days" in GROQ_QUEUE_MESSAGE
