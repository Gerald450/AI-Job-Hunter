"""Applied-list filter for autofill completion rates."""

from processors.ats_boards import board_key, boards_for_applied, completion_pct


def test_board_key_reads_the_apply_url_and_the_stored_ats():
    assert board_key("https://boards.greenhouse.io/acme/jobs/1") == "greenhouse"
    assert board_key("https://stripe.com/jobs/search?gh_jid=99") == "greenhouse"
    assert board_key("https://example.com/jobs/1", ats="Lever") == "lever"
    assert board_key("https://example.com/careers", source="simplify") is None


def test_completion_rate_is_filled_over_filled_plus_unresolved():
    assert completion_pct(8, 2) == 80
    assert completion_pct(0, 0) is None


def test_rates_stay_on_boards_in_the_applied_list():
    rows = boards_for_applied(
        {"greenhouse": 4, "lever": 1},
        {
            "greenhouse": (2, 8, 2),
            "workday": (5, 10, 10),
        },
    )
    assert [row["ats"] for row in rows] == ["greenhouse", "lever"]
    greenhouse = rows[0]
    assert greenhouse["completion_pct"] == 80
    assert greenhouse["runs"] == 2
    lever = rows[1]
    assert lever["runs"] == 0
    assert lever["completion_pct"] is None
