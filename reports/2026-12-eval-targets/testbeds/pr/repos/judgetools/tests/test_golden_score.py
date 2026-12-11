"""tools/golden/score.py: the exact test, per-item scores, order flips, twin controls and the text report."""

from __future__ import annotations

import pytest

import score


def test_exact_binomial_test():
    assert score.binom_two_sided(5, 10) == 1.0
    assert score.binom_two_sided(0, 5) == pytest.approx(2 / 32)
    assert score.binom_two_sided(9, 10) == pytest.approx(22 / 1024)
    assert score.binom_two_sided(0, 0) is None


def calls(item_id: str, rights: list[bool], verdicts: list[str] | None = None, gold: str = "A") -> list[dict]:
    verdicts = verdicts or ["A"] * len(rights)
    return [dict(id=item_id, ok=True, mismatch=False, parsed=True, correct=r, verdict=v, gold=gold, order=k,
                 model_asked="m", model_used=["m"]) for k, (r, v) in enumerate(zip(rights, verdicts))]


def test_rate_of_nothing_has_no_value():
    assert score.rate(0, 0) == dict(k=0, n=0, rate=None, ci95=None)
    assert score.rate(1, 4)["rate"] == 0.25 and score.rate(4, 4)["ci95"][1] == 1.0


def test_per_item_keeps_usable_calls_only():
    rows = calls("a", [True, False]) + [dict(calls("b", [True])[0], ok=False)]
    assert {k: len(v) for k, v in score.per_item(rows).items()} == {"a": 2}


def test_pair_stats_item_scores_flips_and_test():
    rows = calls("a", [True, True], ["A", "B"]) + calls("b", [True, False], ["A", "A"]) + calls("c", [False, False], ["B", "A"])
    s = score.pair_stats(["a", "b", "c"], score.per_item(rows))
    assert s["accuracy"] == 0.5 and s["both_orders_right"]["k"] == 1 and s["order_flip"]["k"] == 1
    assert s["p_vs_chance"] == 1.0


def test_pair_stats_without_calls():
    s = score.pair_stats(["a"], {})
    assert s["items"] == 0 and s["accuracy"] is None and s["ci95"] is None and s["p_vs_chance"] is None


def test_point_stats_recall_by_gold_label():
    rows = calls("a", [True], gold="PASS") + calls("b", [False], gold="PASS") + calls("c", [True], gold="FAIL")
    s = score.point_stats(["a", "b", "c", "d"], score.per_item(rows))
    assert s["items"] == 3 and s["accuracy"] == 0.6667
    assert s["pass_recall"]["rate"] == 0.5 and s["fail_recall"]["rate"] == 1.0


def test_twin_control_is_compared_with_its_base():
    items = [dict(id="base", control=None), dict(id="t", control="padding", base="base")]
    rows = calls("base", [True, True]) + calls("t", [True, False])
    c = score.control_stats(items, score.per_item(rows))["padding"]
    assert (c["lost"], c["gained"], c["pass_rate"]["k"]) == (1, 0, 0) and c["p_mcnemar"] == 1.0


def test_mismatched_calls_are_left_out():
    rows = calls("a", [True]) + [dict(calls("a", [False])[0], mismatch=True, ok=False, order=1)]
    s = score.score([dict(id="a", category="math", format="pairwise", difficulty="close",
                          gold_source="exact numeric answer")], rows)
    assert s["model_mismatch"] == 1 and s["categories"]["math pairwise"]["accuracy"] == 1.0


def test_report_cells():
    assert score.pct(None) == "-" and score.pct(0.5) == "50.0%"
    assert score.ci(None) == "-" and score.ci((0.25, 0.75)) == "25.0-75.0%"
    assert score.p_text(None) == "-" and score.p_text(0.03125) == "0.031"


def test_report_lists_categories_and_controls():
    items = [dict(id="a", category="math", format="pairwise", difficulty="close", gold_source="key"),
             dict(id="t", category="math", format="pairwise", difficulty="close", gold_source="key",
                  control="padding", base="a")]
    rows = calls("a", [True, True], ["A", "B"]) + calls("t", [True, False], ["A", "A"])
    text = score.report(score.score(items, rows))
    assert "math pairwise" in text and "ALL pairwise" in text
    assert "padding    0/1 = 0.0%" in text and "lost 1, gained 0" in text
