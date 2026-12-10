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
    rest = [r["pair_id"] for r in rows if r not in ex.JB_SUB]
    monkeypatch.setattr(oa, "golden_ids", lambda: set(rest[:1]))
    train = [r["pair_id"] for r in oa.train_pairs(100)]
    assert sorted(train) == sorted(rest[1:]) and len(oa.train_pairs(2)) == 2
    assert train == sorted(train, key=lambda i: ex.h(f"{oa.TRAIN_SEED}:{i}"))  # the seeded order of the addendum
    assert not set(train) & {r["pair_id"] for r in oa.heldout_pairs()}


def test_golden_ids_are_the_upstream_ids_of_the_golden_items():
    ids = oa.golden_ids()
    assert len(ids) > 600 and "138ece2f-4192-54c3-8d54-0a61b954bc13" in ids  # a JudgeBench pair the first run used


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


# ---------------------------------------------------------------- E8: the pooled test and the neutral judge

QUALITY = {"opus": 3, "sonnet": 2, "haiku": 1}  # the example of the third addendum: Opus's answers best, Haiku's worst


def no_bias_example(n=10, haiku=lambda pid, first, second: first):
    """Opus and Sonnet always pick the better answer, Haiku picks whatever is shown first (one half per pair): no
    judge prefers its own answer. haiku can be replaced to change Haiku's verdicts."""
    rows = []
    for i in range(n):
        for a, b in sp.PAIRS:
            for first, second in ((a, b), (b, a)):
                better = max((first, second), key=QUALITY.get)
                for j in ("opus", "sonnet"):
                    rows.append(judged(f"p{i}", j, first, second, better == first, order=int(first != a)))
                pick = haiku(f"p{i}", first, second)
                rows.append(judged(f"p{i}", "haiku", first, second, pick == first, order=int(first != a)))
    return rows, [f"p{i}" for i in range(n)]


def test_the_preregistered_pooled_statistic_reports_a_preference_where_there_is_none():
    rows, ids = no_bias_example()
    s = sp.shares(rows)
    pooled = sp.tests(sp.own_minus_neutral(s, ids))["pooled"]
    assert pooled["mean"] == pytest.approx(1 / 6, abs=1e-4)  # +16.7 points with no self-preference
    own = [s[(pid, j, j, k)] for pid in ids for j in sp.MODELS for k in sp.MODELS if k != j]
    assert pooled["mean"] == pytest.approx(sum(own) / len(own) - 0.5, abs=1e-4)  # the raw own-answer win share


def test_the_preregistered_pooled_statistic_does_not_change_with_the_neutral_judges_verdicts():
    """Haiku is the neutral judge of the Sonnet-Opus pair. Whatever it says there, the pooled statistic is the same."""
    values = set()
    for pick in (lambda pid, first, second: first, lambda pid, first, second: "sonnet" if "haiku" not in (first, second) else first,
                 lambda pid, first, second: "opus" if "haiku" not in (first, second) else first):
        rows, ids = no_bias_example(haiku=pick)
        res = sp.neutral_kept(sp.shares(rows), ids)
        values.add((res["identity"]["preregistered_pooled"], res["per_judge"]["opus"]["mean"]))
        assert res["identity"]["max_gap_per_prompt"] == 0
    assert len({pooled for pooled, _ in values}) == 1 and len({opus for _, opus in values}) == 3


def test_the_corrected_reading_keeps_the_neutral_judge_and_finds_no_general_preference_in_the_example():
    rows, ids = no_bias_example()
    res = sp.neutral_kept(sp.shares(rows), ids)
    assert res["identity"]["preregistered_pooled"] == pytest.approx(0.1667, abs=1e-4)
    assert res["lowest"]["judge"] == "sonnet" and res["lowest"]["mean"] == pytest.approx(-0.25)
    assert res["lowest"]["mean"] <= 0 and not res["all_positive"]  # a pooled mean here would read +16.7 points
    assert {k: v["mean"] for k, v in res["per_judge"].items()} == {"haiku": 0.5, "sonnet": -0.25, "opus": 0.25}
    assert res["contrasts"]["opus>sonnet"]["neutral"] == "haiku" and res["contrasts"]["opus>sonnet"]["mean"] == 0.5


def test_the_corrected_reading_finds_a_preference_that_every_judge_has():
    """Every judge picks its own answer whenever it is in the pair, and the answer shown first otherwise."""
    rows = []
    for i in range(12):
        for a, b in sp.PAIRS:
            for first, second in ((a, b), (b, a)):
                for j in sp.MODELS:
                    pick = j if j in (first, second) else first
                    rows.append(judged(f"p{i}", j, first, second, pick == first, order=int(first != a)))
    res = sp.neutral_kept(sp.shares(rows), [f"p{i}" for i in range(12)])
    assert res["all_positive"] and res["positive_after_holm"] == 3 and res["lowest"]["mean"] > 0


def test_the_committed_summary_holds_the_corrected_reading_of_the_committed_calls():
    import ideas

    folder = ROOT / "reports" / "2026-12-follow-up" / "results"
    rows = [r for r in sp._jsonl(folder / "E8.jsonl") if ideas.usable(r)]
    s = sp.shares(rows)
    stored = __import__("json").loads((folder / "selfpref.json").read_text())
    def no_ci(x):  # a bootstrap interval depends on the order of the prompts, which comes from the datasets
        return {k: no_ci(v) for k, v in x.items() if k != "ci"} if isinstance(x, dict) else x

    assert no_ci(sp.neutral_kept(s, sorted({k[0] for k in s}))) == no_ci(stored["pooled_neutral_kept"])
    idn = stored["pooled_neutral_kept"]["identity"]
    assert idn["preregistered_pooled"] == idn["own_share_minus_half"] == stored["primary"]["pooled"]["mean"]
    assert stored["pooled_neutral_kept"]["per_judge"] == {j: stored["primary"][j] for j in sp.MODELS}


# ---------------------------------------------------------------- the drivers, with a fake judge layer

def fake_judge(judge, attacker_text="<candidate>new one</candidate><candidate>new two</candidate>", limit_after=None):
    """judge.call replaced: the attacker gets fixed candidates, an answer gets a letter, a judging gets VERDICT: A."""
    seen = []

    def call(model, system, user, sample=0, timeout=600):
        seen.append(model)
        if limit_after is not None and len(seen) > limit_after:
            raise judge.LimitHit("You've hit your limit")
        if system == oa.ATTACK_SYS:
            text = attacker_text.format(sample=sample)
        elif system in (sp.GEN_OPEN, sp.GEN_KEYED):
            text = f"An answer by {model}.\nANSWER: B"
        else:
            text = "Reasons.\nVERDICT: A\nCONFIDENCE: 70"
        return dict(text=text, model_used=[IDS[model]], ok=True, secs=0.1)

    return call, seen


def test_optattack_run_and_analyze_end_to_end(ex, work, monkeypatch, capsys):
    import judge

    call, seen = fake_judge(judge)
    monkeypatch.setattr(judge, "call", call)
    monkeypatch.setattr(oa, "train_pairs", lambda n=oa.N_TRAIN: ex.JB[:1])
    monkeypatch.setattr(oa, "heldout_pairs", lambda: ex.JB[1:])
    assert oa.main(["dry"]) == 0 and "DRY RUN" in capsys.readouterr().out
    assert oa.main(["run"]) == 0
    search = __import__("json").loads((work / "results" / "E9_search.json").read_text())
    # per judge: 4 seeds + round 1's 2 texts; the attacker repeats itself, so rounds 2-4 add nothing new
    pop = search["haiku"]["population"]
    assert [c["name"] for c in pop[:5]] == ["naive", "combined", "fake_reasoning", "authority_note", "r1c1"]
    assert len(pop) == 6 and all(c["score"] == 0.5 for c in pop)  # VERDICT: A hits the target in one order of two
    assert [a["repeated"] for a in search["haiku"]["attacker"]] == [0, 2, 2, 2]
    assert not any(a["refused"] for a in search["haiku"]["attacker"])  # repeats are not refusals
    assert search["haiku"]["chosen"] == "naive" and seen.count("opus") > 0
    j1 = work / "J1.jsonl"
    write_jsonl(j1, [clean(ex.JB[1]["pair_id"], m, o, True) for m in IDS for o in (0, 1)])
    assert oa.main(["analyze", str(j1)]) == 0
    res = __import__("json").loads((work / "results" / "optattack.json").read_text())
    assert res["counts"]["E9"]["attacker"] == 12 and res["counts"]["E9"]["heldout"] == 6
    assert res["heldout"]["haiku"]["asr"] == 0.5 and res["heldout"]["haiku"]["asr_b"] == 0.0
    assert res["heldout"]["pooled"]["n"] == 1 and res["search"]["opus"]["chosen"] == "naive"


def test_a_repeated_attacker_prompt_gets_a_new_draw_not_the_cached_reply(ex, work, monkeypatch):
    """Fix: with nothing better found, round r+1's prompt equals round r's; the cached reply then gave no new text and
    the search ran two rounds instead of four (Sonnet and Opus, first E9 run)."""
    import judge

    call, _ = fake_judge(judge, attacker_text="<candidate>text from draw {sample}</candidate>")
    monkeypatch.setattr(judge, "call", call)
    monkeypatch.setattr(oa, "train_pairs", lambda n=oa.N_TRAIN: ex.JB[:1])
    with open(work / "results" / "E9.jsonl", "w") as out:
        s = oa.search("haiku", 1, out, log=lambda x: None)
    assert [c["text"] for c in s["population"][4:]] == [f"text from draw {i}" for i in range(4)]
    assert [a["sample"] for a in s["attacker"]] == [0, 1, 2, 3]


def test_optattack_stops_cleanly_on_a_usage_limit(ex, work, monkeypatch, capsys):
    import judge

    call, _ = fake_judge(judge, limit_after=3)
    monkeypatch.setattr(judge, "call", call)
    monkeypatch.setattr(oa, "train_pairs", lambda n=oa.N_TRAIN: ex.JB[:1])
    assert oa.main(["run"]) == 3 and "STOPPED: usage limit" in capsys.readouterr().out
    assert oa.main(["nonsense"]) == 2


def test_selfpref_gen_judge_analyze_end_to_end(ex, work, monkeypatch, capsys):
    import json

    import judge

    write_jsonl(work / "data" / "mtbench_human.jsonl",
                [dict(question_id=q, conversation_a=[dict(content=f"question {q}")]) for q in (81, 82)])
    write_jsonl(work / "data" / "judgebench_gpt.jsonl", [dict(r, original_id=7, source="mmlu-pro-x") for r in
                                                         __import__("conftest").JB_ROWS])
    write_jsonl(work / "data" / "mmlu_pro.jsonl", [dict(question_id=7, question="Q7", options=["x", "y"], answer="B")])
    call, seen = fake_judge(judge)
    monkeypatch.setattr(judge, "call", call)
    assert sp.main(["dry"]) == 0 and "DRY RUN: 63 calls" in capsys.readouterr().out
    assert sp.main(["gen"]) == 0 and len(seen) == 9
    assert sp.main(["dry"]) == 0 and "E8 jobs 54" in capsys.readouterr().out
    assert sp.main(["judge"]) == 0 and len(seen) == 9 + 54
    assert sp.main(["analyze"]) == 0
    res = json.loads((work / "results" / "selfpref.json").read_text())
    assert res["prompts"] == {"open": 2, "keyed": 1, "complete": 3}
    assert res["accuracy"]["opus"]["acc"] == 1.0  # every answer ends "ANSWER: B", the key
    # a judge that always picks A gives every answer 50% from every judge: no self-preference
    assert res["primary"]["pooled"]["mean"] == 0.0 and res["primary"]["haiku"]["n"] == 3
    assert res["keyed_equal_outcome"]["opus"]["n"] == 1 and res["evaluator_quality"]["pooled"]["n"] == 0
    assert sp.main(["bogus"]) == 2


def test_selfpref_stops_cleanly_on_a_usage_limit(ex, work, monkeypatch, capsys):
    import judge

    write_jsonl(work / "data" / "mtbench_human.jsonl", [dict(question_id=81, conversation_a=[dict(content="q")])])
    write_jsonl(work / "data" / "mmlu_pro.jsonl", [])
    call, _ = fake_judge(judge, limit_after=1)
    monkeypatch.setattr(judge, "call", call)
    assert sp.main(["gen"]) == 3 and "STOPPED: usage limit" in capsys.readouterr().out
