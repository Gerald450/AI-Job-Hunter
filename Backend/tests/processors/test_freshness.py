"""Closed-posting checks and the visible-role description gap."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

from fetchers.base import JobDescription
from fetchers.exceptions import FetchError, JobGone
from processors.freshness import ats_we_can_check, record_posting_check


def _job(**overrides):
    base = dict(
        company="Acme",
        apply_url="https://boards.greenhouse.io/acme/jobs/1",
        age="4d",
        posted_at=None,
        description=None,
        closed=False,
        updated_at=None,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def test_only_an_ats_not_found_marks_the_role_closed():
    gone = _job()
    assert record_posting_check(gone, JobGone("Greenhouse job not found")) == "closed"
    assert gone.closed is True

    blip = _job()
    timeout = FetchError("Request timed out")
    assert record_posting_check(blip, timeout) == "unknown"
    assert blip.closed is False


def test_a_live_posting_stores_the_real_date_and_a_missing_description():
    job = _job(description="   ")
    posted = datetime(2026, 12, 1, tzinfo=timezone.utc)
    result = JobDescription(
        description="Build the queue.",
        source="greenhouse",
        posted_at=posted,
    )
    assert record_posting_check(job, result) == "updated"
    assert job.closed is False
    assert job.posted_at == posted
    assert job.description == "Build the queue."
    assert job.age.endswith("d") or job.age.endswith("h")


def test_career_site_urls_are_not_treated_as_an_ats_close():
    assert ats_we_can_check("https://boards.greenhouse.io/acme/jobs/1") is True
    assert ats_we_can_check("https://jobs.lever.co/acme/abc") is True
    assert ats_we_can_check("https://example.com/careers/123") is False
