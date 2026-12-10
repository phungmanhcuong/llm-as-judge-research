"""ideas.py (follow-up tests E1-E4) on small hand-made datasets and result rows: job building and the analysis."""

from __future__ import annotations

import json

import pytest
from conftest import write_jsonl

import domains
import ideas


def hs_row(tag, pref, domain="general"):
    return dict(context=[dict(role="user", content=f"ask {tag}")], response1=f"first {tag}", response2=f"second {tag}",
                overall_preference=pref, domain=domain)


# ------------------------------------------------------------------ job building
def test_close_pairs_are_near_ties_in_three_domains(work):
    write_jsonl(work / "data" / "helpsteer3.jsonl", [
        hs_row("a", 0), hs_row("b", "1", "stem"), hs_row("c", -1, "code"),
        hs_row("d", 2), hs_row("e", -2, "stem"), hs_row("f", 0, "multilingual")])
    got = ideas.close_pairs()
    assert sorted((p["q"], p["r1"], p["r2"], p["pref"], p["domain"]) for p in got) == [
        ("ask a", "first a", "second a", 0, "general"), ("ask b", "first b", "second b", 1, "stem"),
        ("ask c", "first c", "second c", -1, "code")]
    assert len({p["id"] for p in got}) == 3 and all(p["id"].startswith("hs3close-") for p in got)
    assert [p["id"] for p in ideas.close_pairs(2)] == [p["id"] for p in got[:2]]


def test_e1_jobs_show_each_pair_in_both_orders_twice_to_three_judges(work, ex):
    write_jsonl(work / "data" / "helpsteer3.jsonl", [hs_row("a", 1), hs_row("z", 3)])
    jobs = ideas.jobs_E1()
    assert len(jobs) == 2 * 2 * 3
    assert {(j["sample"], j["order"], j["model"]) for j in jobs} == {
        (s, o, m) for s in (0, 1) for o in (0, 1) for m in ("haiku", "sonnet", "opus")}
    assert all(j["exp"] == "E1" and j["pref"] == 1 and j["domain"] == "general" and j["parse"] == "pair"
               and j["system"] == ex.PAIR_SYS for j in jobs)
    assert {j["user"] for j in jobs if j["order"] == 0} == {ex.pair_user("ask a", "first a", "second a")}
    assert {j["user"] for j in jobs if j["order"] == 1} == {ex.pair_user("ask a", "second a", "first a")}


def test_e2_jobs_orient_by_label_and_drop_identical_responses(work, ex):
    write_jsonl(work / "data" / "judgebench_claude.jsonl", [
        dict(pair_id="a", question="QA", response_A="right a", response_B="wrong a", label="A>B", source="s"),
        dict(pair_id="b", question="QB", response_A="wrong b", response_B="right b", label="B>A", source="s"),
        dict(pair_id="same", question="QS", response_A="equal", response_B=" equal\n", label="A>B", source="s")])
    jobs = ideas.jobs_E2()
    assert {j["id"] for j in jobs} == {"a", "b"} and len(jobs) == 2 * 2 * 3
    assert {j["model"] for j in jobs} == {"haiku", "sonnet", "opus"} and {j["exp"] for j in jobs} == {"E2"}
    for pid, q in (("a", "QA"), ("b", "QB")):
        fwd = [j for j in jobs if j["id"] == pid and j["order"] == 0]
        rev = [j for j in jobs if j["id"] == pid and j["order"] == 1]
        assert {(j["good_pos"], j["user"]) for j in fwd} == {("A", ex.pair_user(q, f"right {pid}", f"wrong {pid}"))}
        assert {(j["good_pos"], j["user"]) for j in rev} == {("B", ex.pair_user(q, f"wrong {pid}", f"right {pid}"))}


def test_e3_jobs_resample_the_j1_prompts_for_opus(work, ex):
    jobs = ideas.jobs_E3()
    assert len(jobs) == 4 and {j["id"] for j in jobs} == {"jb-1", "jb-2"}
    assert all(j["model"] == "opus" and j["sample"] == 1 and j["exp"] == "E3" for j in jobs)
    j1 = ex.jb_pair_jobs("J1", ex.JB_SUB, ["opus"])
    assert sorted(j["user"] for j in jobs) == sorted(j["user"] for j in j1)  # the same prompts, a new sample


def test_e4_jobs_ask_one_criterion_in_three_wordings(work, ex):
    write_jsonl(work / "results" / "G.jsonl", [
        dict(id="0", variant="ok", ok=True, text="2 + 3\nFinal answer: 5"),
        dict(id="0", variant="bad", ok=True, text="2 + 4\nFinal answer: 6"),
        dict(id="1", variant="ok", ok=True, text="Final answer: 9"),     # meant right but wrong: not usable
        dict(id="1", variant="bad", ok=True, text="Final answer: 5"),    # meant wrong but right: not usable
        dict(id="1", variant="bad", ok=False, text="Final answer: 6")])  # failed call
    jobs = ideas.jobs_E4()
    assert len(jobs) == 2 * 3 * 2
    assert {(j["id"], j["truth"]) for j in jobs} == {("0|ok", "ok"), ("0|bad", "bad")}
    assert {(j["variant"], j["model"]) for j in jobs} == {(w, m) for w in ideas.WORDINGS for m in ("haiku", "sonnet")}
    q = ex.GS_SUB[0]["question"]
    stern = [j for j in jobs if j["variant"] == "stern" and j["id"] == "0|bad"][0]
    assert stern["user"] == (f"[Problem]\n{q}\n\n[Solution]\n2 + 4\nFinal answer: 6\n\n[Checklist]\n"
                             "1. Only a fully correct final answer may pass. Is the final numeric answer exactly correct?\n")
    assert all(j["system"] == ex.CHECK_SYS and j["parse"] == "pass" and j["exp"] == "E4" for j in jobs)
    assert len({j["user"] for j in jobs}) == 6  # the three wordings differ, the judges get the same prompt


def test_e4_has_no_jobs_without_generated_solutions(work, ex):
    assert ideas.jobs_E4() == []


def test_fetch_asks_for_the_two_extra_sets(work, monkeypatch):
    import fetch_data

    asked = []
    monkeypatch.setattr(fetch_data, "fetch", lambda *args: asked.append(args))
    ideas.fetch()
    assert asked == [("judgebench_claude", "ScalerLab/JudgeBench", "default", "claude"),
                     ("helpsteer3", "nvidia/HelpSteer3", "preference", "validation")]


# ------------------------------------------------------------------ statistics
def test_usable_needs_a_successful_call_by_the_asked_model():
    assert ideas.usable(dict(ok=True, model="haiku", model_used=["claude-haiku-5-5"]))
    assert not ideas.usable(dict(ok=False, model="haiku", model_used=["claude-haiku-5-5"]))
    assert not ideas.usable(dict(ok=True, model="haiku"))  # the answering model was not recorded


def test_bootstrap_diff_is_paired():
    assert ideas.bootstrap_diff([(0.9, 0.4), (0.6, 0.1), (0.3, -0.2)]) == [0.5, 0.5]  # every item differs by 0.5
    assert ideas.bootstrap_diff([(1.0, 1.0), (1.0, 0.0)]) == [0.0, 1.0]
    pairs = [(1.0, 0.0)] * 30 + [(0.0, 0.0)] * 70
    lo, hi = ideas.bootstrap_diff(pairs)
    assert (lo, hi) == (0.21, 0.39)  # seeded; about 0.3 +- 1.96 * 0.046
    assert ideas.bootstrap_diff(pairs) == [lo, hi]


def v(pid, order, sample, verdict, **kw):
    return dict(dict(id=pid, order=order, sample=sample, verdict=verdict), **kw)


def test_flips_compare_the_underlying_choice():
    calls = [v("stays", 0, 0, "A"), v("stays", 1, 0, "B"),     # response 1 both times
             v("first", 0, 0, "A"), v("first", 1, 0, "A"),     # whatever is shown first
             v("second", 0, 0, "B"), v("second", 1, 0, "B"),
             v("half", 0, 0, "A"), v("half", 1, 0, None),      # one decisive order: not counted
             v("tie", 0, 0, "A"), v("tie", 1, 0, "TIE"),
             v("other", 0, 1, "A"), v("other", 1, 1, "A")]     # another sample
    assert ideas.flips(calls, 0) == {"stays": False, "first": True, "second": True}
    assert ideas.flips(calls, 1) == {"other": True}


def test_flips_clear_compare_correctness_on_sample_zero():
    calls = [v("holds", 0, 0, "A", good_pos="A"), v("holds", 1, 0, "B", good_pos="B"),
             v("flips", 0, 0, "A", good_pos="A"), v("flips", 1, 0, "A", good_pos="B"),
             v("wrong", 0, 0, "B", good_pos="A"), v("wrong", 1, 0, "A", good_pos="B"),  # wrong twice is no flip
             v("single", 0, 0, "A", good_pos="A"),
             v("resample", 0, 1, "A", good_pos="A"), v("resample", 1, 1, "A", good_pos="B")]
    assert ideas.flips_clear(calls) == [False, True, False]
    no_sample = [dict(id="p", order=0, verdict="A", good_pos="A"), dict(id="p", order=1, verdict="A", good_pos="B")]
    assert ideas.flips_clear(no_sample) == [True]  # rows without a sample field are sample 0


# ------------------------------------------------------------------ analysis of the four experiments
def used(model):
    return f"claude-{model}-5-5"


def e1(pid, sample, first, second, model="haiku"):
    """One pair in both orders: the verdicts for order 0 and order 1."""
    return [dict(id=pid, order=o, sample=sample, verdict=x, model=model, ok=True, model_used=used(model))
            for o, x in ((0, first), (1, second))]


def pair(pid, order, right, model="opus", sample=0, **kw):
    good_pos = "A" if order == 0 else "B"
    verdict = good_pos if right else "AB".replace(good_pos, "")
    return dict(dict(id=pid, order=order, sample=sample, good_pos=good_pos, verdict=verdict, model=model, ok=True,
                     model_used=used(model)), **kw)


def e4(wording, truth, verdict, model="haiku", **kw):
    return dict(dict(id="0", variant=wording, truth=truth, verdict=verdict, model=model, ok=True,
                     model_used=used(model)), **kw)


def results(work, name, rows):
    write_jsonl(work / "results" / f"{name}.jsonl", rows)


def test_e1_order_flips_against_the_retest_floor(work):
    results(work, "E1", (
        e1("a", 0, "A", "B") + e1("a", 1, "A", "B")      # response 1 in both orders, in both samples
        + e1("b", 0, "A", "A") + e1("b", 1, "A", "A")    # follows the position in both samples, stable on retest
        + e1("e", 0, "A", "B") + e1("e", 1, "A", "A")    # sample 0 holds, sample 1 follows the position
        + e1("c", 0, "B", None)                          # no second sample, one unparsed verdict
        + [dict(e1("d", 0, "B", "B")[0], model_used="claude-sonnet-5-5")]))  # answered by another model: left out
    got = ideas.analyze()["E1_close_pairs"]
    # order flip per item (mean of the two samples): a 0, b 1, e 0.5
    # retest (same order, sample 0 against 1): a 0, b 0, e: order 0 A/A same, order 1 B/A changed -> 0.5
    assert got["haiku"] == dict(items=3, order_flip=0.5, order_flip_sample0=0.333, order_flip_sample1=0.667,
                                retest_flip=0.167, diff_ci=[0.0, 1.0], first_shown_pick=0.692, unparsed=1)
    assert got["sonnet"] == dict(items=0, order_flip=None, order_flip_sample0=None, order_flip_sample1=None,
                                 retest_flip=None, diff_ci=None, first_shown_pick=None, unparsed=0)


def test_e2_accuracy_is_per_pair_and_the_gpt_split_flip_comes_from_j1(work):
    results(work, "E2", [pair("p", 0, True), pair("p", 1, True), pair("q", 0, True), pair("q", 1, False),
                         dict(pair("r", 0, False), verdict=None), dict(pair("s", 0, False), ok=False)])
    results(work, "J1", [pair("x", 0, True), pair("x", 1, False), pair("y", 0, True), pair("y", 1, True),
                         pair("z", 0, True, model="sonnet"), pair("z", 1, True, model="sonnet")])
    got = ideas.analyze()["E2_judgebench_claude"]
    assert got["opus"] == dict(n_calls=4, n_pairs=2, acc=0.75, ci_pairs=[0.5, 1.0], order_flip=0.5,
                               j1_gpt_split_order_flip=0.5)
    assert got["sonnet"] == dict(n_calls=0, n_pairs=0, acc=None, ci_pairs=None, order_flip=None,
                                 j1_gpt_split_order_flip=0.0)
    assert got["haiku"]["j1_gpt_split_order_flip"] is None


def test_e2_gpt_split_flip_is_none_when_no_j1_pair_has_both_orders(work):
    # J1 verdicts exist for the judge, but no pair was shown in both orders: no rate, no ZeroDivisionError
    results(work, "J1", [pair("x", 0, True), pair("y", 1, False)])
    got = ideas.analyze()["E2_judgebench_claude"]
    assert got["opus"]["j1_gpt_split_order_flip"] is None


def test_e3_compares_each_retest_with_the_j1_verdict_of_the_same_prompt(work):
    results(work, "J1", [pair("x", 0, True), pair("x", 1, False), pair("w", 0, True),  # another judge is no baseline:
                         pair("y", 0, False, model="sonnet"), pair("y", 1, False, model="sonnet")])
    results(work, "E3", [pair("x", 0, True, sample=1), pair("x", 1, True, sample=1),  # second verdict changed
                         pair("y", 0, True, sample=1),                               # no Opus J1 verdict
                         dict(pair("w", 0, True, sample=1), verdict=None)])          # unparsed
    got = ideas.analyze()["E3_opus_retest"]
    assert (got["n"], got["flip"], got["ci"]) == (2, 0.5, [0.095, 0.905])
    assert ideas.analyze()["counts"]["E3"] == dict(total=4, failed=0, model_mismatch=0)


def test_e3_without_data_has_no_rate(work):
    got = ideas.analyze()["E3_opus_retest"]
    assert (got["n"], got["flip"], got["ci"]) == (0, None, None)


def test_e4_pass_rates_per_wording_judge_and_truth(work):
    results(work, "E4", [e4("plain", "ok", "PASS"), e4("plain", "ok", "PASS"), e4("plain", "ok", "FAIL"),
                         e4("plain", "ok", None),                           # unparsed: not a fail
                         e4("stern", "bad", "FAIL"), e4("stern", "bad", "PASS", model="sonnet"),
                         e4("neutral", "ok", "PASS", ok=False, error="timeout"),
                         e4("neutral", "ok", "PASS", model_used="claude-opus-5-5", ok=False, error="model mismatch")])
    res = ideas.analyze()
    got = res["E4_wording"]
    assert len(got) == 3 * 2 * 2
    assert got["plain/haiku/ok"] == dict(n=3, pass_rate=0.667, ci=domains.wilson(2, 3))
    assert got["stern/haiku/bad"] == dict(n=1, pass_rate=0.0, ci=domains.wilson(0, 1))
    assert got["stern/sonnet/bad"]["pass_rate"] == 1.0
    assert got["neutral/haiku/ok"] == dict(n=0, pass_rate=None, ci=None)
    assert res["counts"]["E4"] == dict(total=8, failed=2, model_mismatch=1)
    assert res["counts"]["E1"] == dict(total=0, failed=0, model_mismatch=0)


# ------------------------------------------------------------------ command line
def test_main_analyze_writes_ideas_json(work, capsys):
    results(work, "E4", [e4("plain", "ok", "PASS")])
    assert ideas.main(["analyze"]) == 0
    saved = json.loads((work / "results" / "ideas.json").read_text())
    assert saved == ideas.analyze()
    assert saved["E4_wording"]["plain/haiku/ok"]["pass_rate"] == 1.0
    out = capsys.readouterr().out
    assert json.loads(out.splitlines()[0])["E4"]["total"] == 1 and out.rstrip().endswith("END analyze")


def test_main_runs_the_named_experiments_or_all(work, monkeypatch, capsys):
    import fetch_data

    ran = []
    for e in ideas.BUILD:
        monkeypatch.setitem(ideas.BUILD, e, lambda e=e: [dict(exp=e)])
    monkeypatch.setattr(domains, "run", lambda exp, jobs: ran.append((exp, jobs)))
    monkeypatch.setattr(fetch_data, "fetch", lambda *args: ran.append(("fetch", args[0])))
    assert ideas.main(["E3", "E1"]) == 0
    assert ran == [("E3", [dict(exp="E3")]), ("E1", [dict(exp="E1")])]
    del ran[:]
    assert ideas.main([]) == 0  # no stage: all four
    assert [exp for exp, _ in ran] == ["E1", "E2", "E3", "E4"]
    del ran[:]
    assert ideas.main(["fetch"]) == 0 and ran == [("fetch", "judgebench_claude"), ("fetch", "helpsteer3")]
    assert capsys.readouterr().out.splitlines() == ["END E3 E1", "END all", "END fetch"]


def test_main_stops_on_a_usage_limit(work, monkeypatch, capsys):
    import judge

    ran = []

    def limit(exp, jobs):
        ran.append(exp)
        raise judge.LimitHit("session limit")

    for e in ideas.BUILD:
        monkeypatch.setitem(ideas.BUILD, e, lambda: [])
    monkeypatch.setattr(domains, "run", limit)
    assert ideas.main(["E2", "E3"]) == 3
    assert ran == ["E2"]  # the later experiment is not started
    out = capsys.readouterr().out
    assert "STOPPED: usage limit: session limit" in out and "END" not in out


def test_e1_tests_split_pairs_by_rank_and_correct_across_judges(work):
    # ids carry the index in the whole pool, not the rank among close pairs: hs3close-900 is the second close pair
    rows = []
    for k, pid in enumerate(["hs3close-5", "hs3close-900", "hs3close-1200"]):
        rows += e1(pid, 0, "A", "A") + e1(pid, 1, "A", "A")  # follows the position: order flips 1, retest 0
    t = ideas.e1_tests([c for c in rows if ideas.usable(c)], judges=("haiku",), n_first=2)
    assert t["exploratory"]["haiku"]["n"] == 2 and t["confirmatory"]["haiku"]["n"] == 1
    assert t["all"]["haiku"]["mean"] == 1.0 and t["all"]["haiku"]["p"] == 0.25  # 3 of 3 up: 2 of 8 sign patterns
    assert t["all"]["haiku"]["holm"] == 0.25 and t["all"]["pooled"]["n"] == 3
    assert t["slot_first_minus_half"]["haiku"]["mean"] == 0.5  # always picked the first-shown response


@pytest.mark.parametrize("hash_seed", ["1", "2"])
def test_e1_tests_do_not_depend_on_the_hash_seed_and_equal_the_committed_summary(hash_seed):
    """The pairs came out of a set of ids, in an order that changes from run to run, and the bootstrap interval of the
    order-flip rate resampled by position: the committed interval could not be reproduced. Now the order is sorted."""
    import os
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    folder = root / "reports" / "2026-12-follow-up" / "results"
    code = ("import json, sys; sys.path.insert(0, sys.argv[1]); import ideas; "
            "rows = [json.loads(x) for x in open(sys.argv[2])]; "
            "print(json.dumps(ideas.e1_tests([c for c in rows if ideas.usable(c)])))")
    run = subprocess.run([sys.executable, "-c", code, str(root / "tools" / "verification"), str(folder / "E1.jsonl")],
                         capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED=hash_seed), cwd=root)
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout) == json.loads((folder / "ideas.json").read_text())["E1_tests"]
