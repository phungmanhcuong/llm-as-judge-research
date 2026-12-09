"""Tests for ideas.py and domains.py survivors. Uses the conftest fixtures and test_ideas helpers."""

import domains
import ideas
from conftest import write_jsonl
from test_domains import both
from test_ideas import e1, e4, pair, results


def test_e1_item_needs_both_orders_decisive_in_both_samples(work):
    # h: sample 0 decisive in both orders, sample 1 decisive only in order 0. Its retest (order 0) exists, but no
    # sample-1 flip can be computed, so h is not an item (the code must not look up f1["h"])
    results(work, "E1", e1("a", 0, "A", "B") + e1("a", 1, "A", "B") + e1("h", 0, "A", "A") + e1("h", 1, "A", None))
    got = ideas.analyze()["E1_close_pairs"]["haiku"]
    assert (got["items"], got["order_flip"], got["retest_flip"]) == (1, 0.0, 0.0)


def test_e3_flip_rate_is_the_share_of_changed_verdicts(work):
    results(work, "J1", [pair(i, 0, True) for i in ("x", "y", "w")])
    results(work, "E3", [pair("x", 0, False, sample=1), pair("y", 0, True, sample=1), pair("w", 0, True, sample=1)])
    got = ideas.analyze()["E3_opus_retest"]
    # 1 of 3 changed; Wilson(1, 3) is not symmetric: [0.061, 0.792]
    assert (got["n"], got["flip"], got["ci"]) == (3, 0.333, [0.061, 0.792])


def test_e4_cells_keep_correct_and_wrong_solutions_apart(work):
    results(work, "E4", [e4("plain", "ok", "PASS"), e4("plain", "bad", "FAIL")])
    got = ideas.analyze()["E4_wording"]
    assert got["plain/haiku/ok"] == dict(n=1, pass_rate=1.0, ci=domains.wilson(1, 1))
    assert got["plain/haiku/bad"] == dict(n=1, pass_rate=0.0, ci=domains.wilson(0, 1))


def test_e2_takes_175_pairs(work, ex):
    rows = [dict(pair_id=f"p{i}", question="Q", response_A=f"a{i}", response_B=f"b{i}", label="A>B", source="s")
            for i in range(180)]
    write_jsonl(work / "data" / "judgebench_claude.jsonl", rows)
    assert len({j["id"] for j in ideas.jobs_E2()}) == 175


def test_control_cell_at_exactly_95_percent_is_not_flagged():
    calls = []
    for i in range(20):
        calls += both(f"c{i}", "control", i > 0, i > 0)  # 19 of 20 right in both orders: 0.95
    res = domains.analyze(calls)
    assert res["law/haiku"]["control"]["acc"] == 0.95 and res["control_below_95"] == []
    calls[0:2] = both("c0", "control", False, False)
    calls[2:4] = both("c1", "control", False, False)  # 18 of 20: 0.90 is flagged
    assert domains.analyze(calls)["control_below_95"] == ["law/haiku"]
