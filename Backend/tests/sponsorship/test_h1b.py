"""H-1B employer name matching against the FY2026 disclosure aggregate."""

from sponsorship.h1b import (
    employer_index,
    find_recent_sponsor,
    normalize_employer,
    reload_employer_index,
)


def test_normalize_strips_legal_suffixes_and_platform_words():
    assert normalize_employer("Stripe, LLC") == "stripe"
    assert normalize_employer("Meta Platforms, Inc") == "meta"
    assert normalize_employer("Amazon.com Services LLC") == "amazon"
    assert normalize_employer("OpenAI OpCo, LLC") == "openai opco"
    assert normalize_employer("Unknown") == "unknown"


def test_unknown_company_is_not_a_sponsor():
    assert find_recent_sponsor("Unknown") is None
    assert find_recent_sponsor("") is None
    assert find_recent_sponsor(None) is None


def test_fy2026_index_matches_board_names():
    reload_employer_index()
    index = employer_index()
    assert index, "h1b_employers.json is missing"

    stripe = find_recent_sponsor("Stripe")
    assert stripe is not None
    assert stripe["filings"] >= 1
    assert "Stripe" in stripe["name"]

    openai = find_recent_sponsor("OpenAI")
    assert openai is not None
    assert openai["filings"] >= 1

    perplexity = find_recent_sponsor("Perplexity")
    assert perplexity is not None
    assert perplexity["name"] == "Perplexity AI, Inc."


def test_explicit_board_misses_stay_unmatched():
    reload_employer_index()
    assert find_recent_sponsor("Agave") is None
    assert find_recent_sponsor("Cursor") is None
