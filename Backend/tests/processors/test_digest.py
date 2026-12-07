"""Digest of new Today-queue roles after a scheduled ingest."""

from __future__ import annotations

from types import SimpleNamespace

from processors.digest import (
    deliver_queue_digest,
    digest_body,
    digest_line,
    select_digest_jobs,
)


def _job(**overrides):
    base = dict(
        company="Acme",
        role="Software Engineer",
        age="1d",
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


def test_digest_skips_applied_and_flagged():
    applied = _job(company="Applied Co", applied=True, sponsorship_available=True)
    flagged = _job(company="Flagged Co", flagged=True, sponsorship_available=True)
    fresh = _job(company="Stripe", role="New Grad", sponsorship_available=None)
    chosen = select_digest_jobs([applied, flagged, fresh])
    assert [job.company for job in chosen] == ["Stripe"]


def test_digest_skips_explicit_refusal_and_keeps_unknown():
    refusal = _job(company="NoVisa", no_sponsorship=True, sponsorship_available=False)
    unknown = _job(company="Cursor", sponsorship_available=None)
    chosen = select_digest_jobs([refusal, unknown])
    assert [job.company for job in chosen] == ["Cursor"]
    assert "Unknown" in digest_line(unknown)


def test_digest_orders_sponsors_before_unknown_at_the_same_age():
    sponsors = _job(company="Zebra", sponsorship_available=True, age="1d")
    unknown = _job(company="Cursor", age="1d")
    lines = [digest_line(job) for job in select_digest_jobs([unknown, sponsors])]
    assert lines[0].startswith("Zebra —")
    assert "Sponsors!" in lines[0]
    assert "Unknown" in lines[1]


def test_empty_digest_does_not_notify():
    sent: list[tuple[str, str]] = []
    summary = deliver_queue_digest(
        [_job(applied=True), _job(flagged=True)],
        notify=lambda title, body: sent.append((title, body)),
    )
    assert summary is None
    assert sent == []


def test_digest_notifies_with_a_short_body():
    sent: list[tuple[str, str]] = []
    jobs = [
        _job(company=f"Co{i}", role=f"Role {i}", age="1d", sponsorship_available=True)
        for i in range(6)
    ]
    summary = deliver_queue_digest(jobs, notify=lambda title, body: sent.append((title, body)))
    assert summary is not None
    assert summary.startswith("6 new roles on Today")
    assert len(summary.splitlines()) == 7
    title, body = sent[0]
    assert title == "6 new roles on Today"
    assert "and 2 more" in body
    assert body.count(" · ") == 4


def test_body_stays_short_enough_for_a_notification():
    lines = [f"Company {i} — A very long role title that keeps going ({i})" for i in range(8)]
    assert len(digest_body(lines, limit=4)) <= 240
