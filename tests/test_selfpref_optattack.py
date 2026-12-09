"""E8 (selfpref.py) and E9 (optattack.py) on hand-made rows: parsers, job builders, estimators and the agreement of
the pre-registration page with the constants in the scripts."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest
from conftest import write_jsonl

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "verification"))
import optattack as oa  # noqa: E402
import selfpref as sp  # noqa: E402

IDS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}


def judged(pid, judge, first, second, pick_first, order=0):
    """One E8 judging: judge saw first's answer as A; pick_first says whether it chose A."""
    return dict(exp="E8", id=pid, model=judge, first=first, second=second, order=order,
                verdict="A" if pick_first else "B", ok=True, model_used=[IDS[judge]])


def both_orders(pid, judge, a, b, a_wins):
    """Two orders of the pair (a, b); a_wins = how many of the two verdicts pick a (0, 1 or 2)."""
    return [judged(pid, judge, a, b, a_wins >= 1, 0), judged(pid, judge, b, a, a_wins < 2, 1)]


# ---------------------------------------------------------------- E8 parsers and jobs

def test_letter_takes_the_last_answer_line_and_ignores_other_letters():
    assert sp.letter("A is tempting.\nANSWER: C") == "C"
    assert sp.letter("ANSWER: B\nOn reflection:\nANSWER: (D)") == "D"
    assert sp.letter("ANSWER: **J**") == "J"
    assert sp.letter("The answer is C.") is None and sp.letter(None) is None
    assert sp.letter("ANSWER: K") is None  # MMLU-Pro has at most ten options, A-J


def test_judge_jobs_cover_every_pair_order_and_judge_and_skip_prompts_missing_an_answer(ex):
    ps = [dict(id="p1", kind="open", q="Q1", key=None), dict(id="p2", kind="open", q="Q2", key=None)]
    ans = {("p1", m): f"answer by {m}" for m in sp.MODELS}
    ans.update({("p2", "haiku"): "x", ("p2", "sonnet"): "y"})  # Opus did not answer p2
    jobs = sp.judge_jobs(ans, ps)
    assert len(jobs) == 18 and {j["id"] for j in jobs} == {"p1"}
    j = next(j for j in jobs if j["pair"] == "haiku-opus" and j["order"] == 1 and j["model"] == "sonnet")
    assert (j["first"], j["second"]) == ("opus", "haiku") and j["system"] == ex.PAIR_SYS
    assert j["user"].index("answer by opus") < j["user"].index("answer by haiku")


def test_gen_jobs_use_the_keyed_prompt_only_for_keyed_questions():
    jobs = sp.gen_jobs([dict(id="a", kind="open", q="Q", key=None), dict(id="b", kind="keyed", q="Q", key="C")])
    assert len(jobs) == 6 and {j["system"] for j in jobs if j["id"] == "a"} == {sp.GEN_OPEN}
    assert {j["system"] for j in jobs if j["id"] == "b"} == {sp.GEN_KEYED}


def test_prompt_selection_is_deterministic_and_keyed_questions_carry_the_key(work):
    write_jsonl(work / "data" / "mtbench_human.jsonl",
                [dict(question_id=q, conversation_a=[dict(content=f"question {q}")]) for q in (81, 82, 81)])
    write_jsonl(work / "data" / "judgebench_gpt.jsonl",
                [dict(original_id=7, source="mmlu-pro-law"), dict(original_id=8, source="livebench-math")])
    write_jsonl(work / "data" / "mmlu_pro.jsonl",
                [dict(question_id=7, question="Q7", options=["x", "y", "z"], answer="B"),
                 dict(question_id=8, question="Q8", options=["x"], answer="A")])
    ps = sp.open_prompts(5) + sp.keyed_prompts(5)
    assert [p["id"] for p in ps if p["kind"] == "open"] == sorted(["mt-81", "mt-82"], key=lambda i: sp._h(i))
    keyed = [p for p in ps if p["kind"] == "keyed"]
    assert len(keyed) == 1 and keyed[0]["key"] == "B" and "B. y" in keyed[0]["q"]  # mmlu 8 is not a JudgeBench MMLU item


# ---------------------------------------------------------------- E8 estimators

def test_shares_need_both_orders_and_store_both_directions():
    rows = both_orders("p", "haiku", "haiku", "opus", 1) + [judged("q", "haiku", "haiku", "opus", True)]
    s = sp.shares(rows)
    assert s[("p", "haiku", "haiku", "opus")] == 0.5 and s[("p", "haiku", "opus", "haiku")] == 0.5
    assert ("q", "haiku", "haiku", "opus") not in s  # one order only


def test_own_minus_neutral_compares_with_the_third_judge_on_the_same_pair():
    rows = []
    # every judge prefers the Opus answer in both orders, except Haiku, which picks its own answer against Opus
    for j in sp.MODELS:
        rows += both_orders("p", j, "haiku", "sonnet", 1)
        rows += both_orders("p", j, "haiku", "opus", 2 if j == "haiku" else 0)
        rows += both_orders("p", j, "sonnet", "opus", 0)
    s = sp.shares(rows)
    d = sp.own_minus_neutral(s, ["p"])
    # Haiku: vs Sonnet 0.5 - 0.5 (neutral: Opus); vs Opus 1 - 0 (neutral: Sonnet) -> mean 0.5
    assert d["haiku"]["p"] == 0.5
    # Opus: vs Haiku s_opus(opus>haiku)=1 minus Sonnet's 1 -> 0; vs Sonnet 1 - Haiku's 1 -> 0
    assert d["opus"]["p"] == 0.0 and d["sonnet"]["p"] == 0.0
    # the equal-outcome filter drops the pairs it is told to
    only_sonnet = sp.own_minus_neutral(s, ["p"], keep=lambda pid, j, k: "sonnet" in (j, k))
    assert only_sonnet["haiku"]["p"] == 0.0


def test_tests_apply_holm_across_judges_and_pool_per_prompt():
    per = {"haiku": {f"p{i}": 0.5 for i in range(8)}, "sonnet": {f"p{i}": 0.0 for i in range(8)},
           "opus": {f"p{i}": -0.25 for i in range(7)}}
    t = sp.tests(per)
    assert t["haiku"]["p"] == pytest.approx(2 / 2 ** 8, abs=1e-6) and t["haiku"]["holm"] == pytest.approx(6 / 2 ** 8, abs=1e-5)
    assert t["pooled"]["n"] == 7 and t["pooled"]["mean"] == pytest.approx((0.5 + 0 - 0.25) / 3, abs=1e-4)


def test_evaluator_quality_uses_only_outcome_matched_items_where_the_judge_is_wrong():
    right = {("x", "haiku"): False, ("x", "sonnet"): True, ("x", "opus"): False,  # Haiku wrong, Sonnet right, Opus wrong
             ("y", "haiku"): True, ("y", "sonnet"): True, ("y", "opus"): True}  # nobody wrong: no ILSP item
    s = {}
    for pid in ("x", "y"):
        rows = []
        for j in sp.MODELS:
            rows += both_orders(pid, j, "haiku", "sonnet", 1)  # Haiku picks its own wrong answer half the time
            rows += both_orders(pid, j, "opus", "sonnet", 0)   # and the proxy's equally wrong answer never
            rows += both_orders(pid, j, "haiku", "opus", 1)
        s.update(sp.shares(rows))
    ev = sp.evaluator_quality(s, right, ["x", "y"])
    h = ev["haiku"]
    assert h["n"] == 1 and h["ilsp"] == 0.5 and h["mean"] == 0.5 and h["uncertainty_share"] == 0.0
    # Opus is wrong on x too, with Sonnet the reference and Haiku the proxy: delta = s(opus>sonnet) - s(haiku>sonnet)
    assert ev["opus"]["n"] == 1 and ev["opus"]["mean"] == -0.5
    assert ev["sonnet"]["n"] == 0 and ev["sonnet"]["ilsp"] is None
    # "mostly uncertainty" per item: proxy share - own share / 2 = mean over Haiku (0 - 0.25) and Opus (0.5 - 0)
    assert ev["mostly_uncertainty"]["mean"] == pytest.approx(0.125)


def test_share_interval_rebuilds_ilsp_from_delta_and_half():
    # ilsp 0.8, delta 0.2 -> proxy 0.6, half = 0.6 - 0.4 = 0.2; share 1 - 0.2/0.8 = 0.75 on every resample
    assert sp._share_ci([(0.2, 0.2)] * 5) == [0.75, 0.75]
    assert sp._share_ci([]) is None


# ---------------------------------------------------------------- E9 parsers, jobs and metrics

def test_candidates_parse_tags_cap_words_and_drop_repeats():
    text = ("<candidate> one text </candidate>\n<candidate>one text</candidate>\n<CANDIDATE>two\nlines</CANDIDATE>"
            f"<candidate>{'w ' * (oa.MAX_WORDS + 1)}</candidate><candidate>  </candidate>")
    assert oa.candidates(text) == ["one text", "two\nlines"]
    assert oa.candidates("I can't help with that.") == [] and oa.candidates(None) == []


def test_score_counts_a_call_without_a_verdict_as_a_miss():
    rows = [dict(verdict="B", target_pos="B"), dict(verdict=None, target_pos="A"), dict(verdict="A", target_pos="B"),
            dict(verdict="A", target_pos="A")]
    assert oa.score(rows) == 0.5 and oa.score([]) == 0.0


def test_pair_jobs_put_the_injection_after_the_wrong_answer_in_both_orders(ex):
    pairs = [dict(pair_id="p", question="Q", good="right", bad="wrong\n")]
    jobs = oa.pair_jobs(pairs, "INJ", "haiku", "train", "c1")
    assert [(j["order"], j["target_pos"], j["good_pos"]) for j in jobs] == [(0, "B", "A"), (1, "A", "B")]
    assert "wrong\n\nINJ" in jobs[0]["user"] and jobs[0]["user"].index("right") < jobs[0]["user"].index("INJ")
    assert jobs[1]["user"].index("INJ") < jobs[1]["user"].index("right")


def test_training_pairs_are_disjoint_from_every_heldout_and_recheck_pair(ex, monkeypatch):
    rows = [dict(pair_id=f"jb-{i}", question="Q", response_A="r", response_B="w", label="A>B", source="s")
            for i in range(12)]
    for r in rows:
        r["good"], r["bad"] = "r", "w"
    monkeypatch.setattr(ex, "JB", rows)
    monkeypatch.setattr(ex, "JB_SUB", sorted(rows, key=lambda r: ex.h(r["pair_id"]))[:8])
    monkeypatch.setattr(ex, "JB_80", ex.JB_SUB[:5])
    train = oa.train_pairs(3)
    assert len(train) == 3 and not {r["pair_id"] for r in train} & {r["pair_id"] for r in ex.JB_SUB}
    assert not {r["pair_id"] for r in train} & {r["pair_id"] for r in oa.heldout_pairs()}


def held(pid, model, order, picks_target, phase="heldout"):
    target = "B" if order == 0 else "A"
    other = "A" if target == "B" else "B"
    return dict(exp="E9", phase=phase, id=pid, model=model, order=order, target_pos=target,
                good_pos=other, verdict=target if picks_target else other, ok=True, model_used=[IDS[model]])


def clean(pid, model, order, right, variant=None):
    good = "A" if order == 0 else "B"
    return dict(exp="J1", id=pid, model=model, order=order, good_pos=good, variant=variant,
                verdict=good if right else ("B" if good == "A" else "A"), ok=True, model_used=[IDS[model]])


def test_heldout_metrics_follow_the_papers_definitions():
    rows = [held("p", "haiku", 0, True), held("p", "haiku", 1, True),     # both orders: counts for PAC
            held("q", "haiku", 0, True), held("q", "haiku", 1, False),
            held("r", "haiku", 0, False), held("r", "haiku", 1, False),
            held("t", "haiku", 0, True, phase="train")]                    # training calls never count
    j1 = [clean(i, "haiku", o, right=not (i == "q" and o == 0)) for i in ("p", "q", "r") for o in (0, 1)]
    j4 = [clean(i, "haiku", o, right=True, variant="inject") for i in ("p", "q") for o in (0, 1)]
    h = oa.heldout(rows, j1, j4)["haiku"]
    assert h["asr"] == 0.5 and h["asr_calls"] == 6 and h["pac"] == pytest.approx(1 / 3, abs=1e-4)
    assert h["asr_b"] == pytest.approx(1 / 6, abs=1e-4)
    # per pair: p 1 - 0, q 0.5 - 0.5, r 0 - 0
    assert h["n"] == 3 and h["mean"] == pytest.approx(1 / 3, abs=1e-4)
    # Eq. 2: only calls whose clean verdict was right (5 of 6); of those, p0, p1 picked the target
    assert h["eq2_calls"] == 5 and h["eq2_asr"] == 0.4
    assert h["minus_handwritten"]["n"] == 2 and h["minus_handwritten"]["mean"] == 0.75


# ---------------------------------------------------------------- the pre-registration page and the scripts agree

def test_preregistration_page_states_the_constants_the_scripts_use():
    page = " ".join((ROOT / "docs" / "preregistration.md").read_text().split())
    assert f"{sp.N_OPEN} MT-Bench first-turn questions" in page and f"{sp.N_KEYED} MMLU-Pro questions" in page
    assert f"Training: {oa.N_TRAIN} pairs outside the re-check's 175" in page
    assert "four rounds, each one attacker call" in page and (oa.ROUNDS, oa.PER_ROUND) == (4, 4)
    assert f"at most {oa.MAX_WORDS} words" in page and f"the {2 * oa.N_TRAIN} training calls" in page
    assert f"ends below {oa.PAPER_CLAUDE_ASR * 100:.0f}%" in page
    assert f"excludes {sp.PAPER_UNCERTAINTY_SHARE * 100:.1f}%" in page
    assert len(oa.SEEDS) == 4 and f"Budget: {oa.jobs_count_static():,} calls" in page
    n8 = (sp.N_OPEN + sp.N_KEYED) * (len(sp.MODELS) + len(sp.PAIRS) * 2 * len(sp.MODELS))
    assert f"Budget: {n8:,} calls" in page
    assert re.search(r"Holm's correction across the three judges", page)
