import polars as pl

from src.review import _pct, summarise, summary_lines


def _free() -> pl.DataFrame:
    return pl.DataFrame({
        "match_id": [1, 1, 1, 1], "possession_id": ["a", "a", "b", "b"], "status": ["marked", "free", "wrong side", "marked"],
        "targeted": [True, True, True, False], "won_ball": [False, True, False, False],
    })


def _rev() -> pl.DataFrame:  # the unmarked runners of _free, with step 16's extra columns
    return pl.DataFrame({
        "match_id": [1, 1], "possession_id": ["a", "b"], "reachable": [True, False], "picked_up": [False, True],
        "targeted": [True, True], "won_ball": [True, False], "runner_shot": [True, False], "runner_xg": [0.3, 0.0], "runner_goal": [False, False],
    })


def test_summarise_counts():
    s = summarise(_free(), _rev(), n_crosses=3)
    assert (s["crosses"], s["crosses_unmarked"], s["runners"]) == (3, 2, 4)
    assert (s["marked"], s["free"], s["wrong_side"], s["unmarked"]) == (2, 1, 1, 2)
    assert (s["reachable"], s["picked_up"], s["still_out"], s["still_won"], s["still_shots"]) == (1, 1, 1, 1, 1)
    assert (s["marked_out"], s["marked_won"]) == (1, 0)


def test_summary_lines_and_pct():
    s = summarise(_free(), _rev(), n_crosses=3)
    lines = summary_lines(s, s)
    assert len(lines) == 5 and all(t.startswith("- ") for t in lines)
    assert "Marked (a defender goal-side within 4 m) 50%" in lines[1]
    assert _pct(0, 0) == "–" and _pct(1, 3) == "33%"
