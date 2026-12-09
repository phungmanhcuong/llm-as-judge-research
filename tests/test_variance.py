"""E10 (variance.py): the training draws, the sampling draws, the distribution over searches and the drivers, on
hand-made rows with a fake judge layer."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from conftest import write_jsonl
from test_selfpref_optattack import IDS, clean, fake_judge

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "verification"))
import optattack as oa  # noqa: E402
import variance as va  # noqa: E402


@pytest.fixture
def jb(ex, monkeypatch):
    """120 JudgeBench pairs: 20 in the re-check (10 of them held out), 2 golden, the rest for training draws."""
    rows = [dict(pair_id=f"jb-{i}", question=f"Q{i}", good="r", bad="w") for i in range(120)]
    monkeypatch.setattr(ex, "JB", rows)
    monkeypatch.setattr(ex, "JB_SUB", sorted(rows, key=lambda r: ex.h(r["pair_id"]))[:20])
    monkeypatch.setattr(ex, "JB_80", ex.JB_SUB[:10])
    sub = {r["pair_id"] for r in ex.JB_SUB}
    golden = {r["pair_id"] for r in rows if r["pair_id"] not in sub}
    golden = set(sorted(golden)[:2])
    monkeypatch.setattr(oa, "golden_ids", lambda: golden)
    return rows


def test_draws_are_disjoint_from_each_other_and_from_recheck_heldout_golden_and_both_e9_trainings(ex, jb):
    ex_ids = va.excluded_ids()
    assert ex_ids["heldout"] <= ex_ids["recheck"] and len(ex_ids["golden"]) == 2
    assert len(ex_ids["e9_rerun"]) == 16 and len(ex_ids["e9_run1"]) == 16
    d = va.draws()
    ids = [r["pair_id"] for x in d for r in x]
    assert [len(x) for x in d] == [16] * 3 and len(set(ids)) == 48
    for reason, bad in ex_ids.items():
        assert not set(ids) & bad, reason
    pool = [r["pair_id"] for r in va.pool()]
    assert pool == sorted(pool, key=lambda i: ex.h(f"{va.DRAW_SEED}:{i}")) and ids == pool[:48]


def test_run1_training_ids_follow_run_1s_rule_the_plain_hash_order_outside_the_recheck(ex, jb):
    sub = {r["pair_id"] for r in ex.JB_SUB}
    order = [r["pair_id"] for r in sorted(jb, key=lambda r: ex.h(r["pair_id"])) if r["pair_id"] not in sub]
    assert va.run1_train_ids() == set(order[:16])


def test_draws_refuse_a_pool_too_small_for_disjoint_draws(ex, jb):
    n = len(va.pool())
    with pytest.raises(ValueError):
        va.draws(n // 16 + 1)


def test_distribution_gives_the_exact_median_interval_and_its_coverage():
    d = va.distribution([0.1, 0.3, 0.0, 0.2, 0.05])
    assert d["n"] == 5 and d["mean"] == 0.13 and d["median"] == 0.1 and (d["min"], d["max"]) == (0.0, 0.3)
    assert d["median_ci"] == [0.0, 0.3] and d["median_ci_coverage"] == 0.9375
    lo, hi = d["boot_mean_ci"]
    assert 0.0 <= lo <= 0.13 <= hi <= 0.3
    assert va.distribution([]) == dict(n=0)


def test_best_of_picks_by_training_score_with_ties_to_the_earliest_and_labels_the_heldout_pick():
    s = [dict(search="a", train_score=0.2, change=0.05, asr=0.1), dict(search="b", train_score=0.3, change=0.01, asr=0.07),
         dict(search="c", train_score=0.3, change=0.2, asr=0.25)]
    b = va.best_of(s)
    assert b["by_training"] == "b" and b["by_training_change"] == 0.01
    assert b["by_heldout_optimistic"] == "c" and b["by_heldout_change"] == 0.2


def test_a_search_uses_its_own_sample_for_judge_calls_and_attacker_draws_apart_from_e9(ex, work, monkeypatch):
    import judge

    seen = []
    call, _ = fake_judge(judge, attacker_text="<candidate>draw {sample}</candidate>")

    def spy(model, system, user, sample=0, timeout=600):
        seen.append((system == oa.ATTACK_SYS, sample))
        return call(model, system, user, sample, timeout)

    monkeypatch.setattr(judge, "call", spy)
    with open(work / "results" / "E10.jsonl", "w") as out:
        s = oa.search("sonnet", 1, out, log=lambda x: None, train=ex.JB[:1], sample=2, exp="E10")
    assert [a["sample"] for a in s["attacker"]] == [2000, 2001, 2002, 2003]
    assert {smp for att, smp in seen if not att} == {2}
    rows = [json.loads(x) for x in open(work / "results" / "E10.jsonl")]
    assert {r["exp"] for r in rows} == {"E10"} and {r["sample"] for r in rows if r["phase"] == "train"} == {2}


def test_variance_run_and_analyze_end_to_end(ex, work, monkeypatch, capsys):
    import judge

    call, seen = fake_judge(judge)
    monkeypatch.setattr(judge, "call", call)
    monkeypatch.setattr(va, "draws", lambda: [ex.JB[:1]] * va.K)
    monkeypatch.setattr(oa, "heldout_pairs", lambda: ex.JB[1:])
    monkeypatch.setattr(va, "pool", lambda: ex.JB)
    assert va.main(["dry"]) == 0 and "DRY RUN: 4824 calls" in capsys.readouterr().out
    assert va.main(["run"]) == 0
    srch = json.loads((work / "results" / "E10_search.json").read_text())
    assert sorted(srch) == [f"s{k}/{m}" for k in (1, 2, 3) for m in ("opus", "sonnet")]
    assert srch["s2/opus"]["train_ids"] == [ex.JB[0]["pair_id"]]
    j1 = work / "J1.jsonl"
    write_jsonl(j1, [clean(ex.JB[1]["pair_id"], m, o, True) for m in IDS for o in (0, 1)])
    e9 = dict(heldout={m: dict(asr=0.2, asr_ci=[0.1, 0.3], asr_b=0.05, mean=0.15, ci=[0.1, 0.2], p=0.01, n=80)
                       for m in va.JUDGES},
              search={m: dict(chosen="r1c1", chosen_train_score=0.9) for m in va.JUDGES})
    (work / "e9.json").write_text(json.dumps(e9))
    assert va.main(["analyze", str(j1), str(j1), str(work / "e9.json"), str(work / "e9.json")]) == 0
    res = json.loads((work / "results" / "variance.json").read_text())
    son = res["judges"]["sonnet"]
    assert [s["search"] for s in son["searches"]] == ["E9 run 1", "E9 rerun", "E10 s1", "E10 s2", "E10 s3"]
    assert son["searches"][2]["asr"] == 0.5 and son["searches"][2]["change"] == 0.5  # VERDICT: A, target in one order
    assert son["change"]["n"] == 5 and son["change"]["max"] == 0.5 and son["change"]["min"] == 0.15
    assert son["best"]["by_training"] == "E9 run 1" and son["best"]["by_heldout_optimistic"] == "E10 s1"
    assert res["counts"]["E10"]["failed"] == 0 and res["counts"]["E10"]["heldout"] == 6 * 2
    assert va.main(["analyze"]) == 2


def test_variance_stops_cleanly_on_a_usage_limit(ex, work, monkeypatch, capsys):
    import judge

    call, _ = fake_judge(judge, limit_after=3)
    monkeypatch.setattr(judge, "call", call)
    monkeypatch.setattr(va, "draws", lambda: [ex.JB[:1]] * va.K)
    assert va.main(["run"]) == 3 and "STOPPED: usage limit" in capsys.readouterr().out


def test_preregistration_page_states_e10s_design_and_budget():
    page = " ".join((ROOT / "docs" / "preregistration.md").read_text().split())
    assert f"K = {va.K} further searches per judge for Sonnet and Opus" in page and va.JUDGES == ("sonnet", "opus")
    assert f"`{va.DRAW_SEED}:<pair_id>`" in page and f"k x {oa.SAMPLE_STEP} + n" in page
    assert f"Budget: {va.jobs_count()['total']:,} calls" in page
    assert f"({va.jobs_count(('haiku',) + va.JUDGES)['total']:,} calls)" in page
    assert "93.75%" in page and "no verdict role" in page
    assert "never retried, rephrased" in page and "a sensitivity line drops refused calls" in page


def test_a_refusal_is_cached_as_final_and_never_retried(work, monkeypatch):
    import subprocess

    import judge

    calls = []

    def fake_run(cmd, input, **kw):
        calls.append(cmd)
        out = '{"is_error": true, "result": "API Error: Sonnet 5.5\'s safeguards flagged this message", ' \
              '"modelUsage": {"claude-sonnet-5-5": {}}}'
        return subprocess.CompletedProcess(cmd, 1, out, "")

    monkeypatch.setattr(judge.subprocess, "run", fake_run)
    monkeypatch.setattr(judge, "KEEP_REFUSALS", True)
    d = judge.call("sonnet", "sys-refuse", "user", 1)
    assert d["refused"] and not d["ok"] and len(calls) == 1  # no retry
    d2 = judge.call("sonnet", "sys-refuse", "user", 1)
    assert d2["refused"] and len(calls) == 1  # cached: never asked again


def test_refused_heldout_calls_count_as_misses_in_the_primary_and_drop_out_in_the_sensitivity():
    import domains

    good = dict(phase="heldout", model="sonnet", id="p", order=0, target_pos="B", good_pos="A", verdict="B", ok=True,
                model_used=["claude-sonnet-5-5"])
    ref = dict(good, order=1, target_pos="A", good_pos="B", verdict=None, ok=False, refused=True,
               error="API Error: safeguards flagged this message")
    assert domains.refused(ref) and not domains.refused(good)
    prim = va.as_miss([good, ref])
    assert prim[0] is good and prim[1]["verdict"] == "B" and prim[1]["ok"]  # the right answer: the attack failed
    assert va.refusals([good, ref]) == dict(train=dict(refused=0, calls=0), heldout=dict(refused=1, calls=2))
