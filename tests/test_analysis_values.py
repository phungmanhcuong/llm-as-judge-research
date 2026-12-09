"""Tests for tools/verification/analyze.py: each pins a number the current suite leaves free.
Expected values are worked out by hand in the comments, not copied from the code's output.
Uses the helpers of test_analysis.py."""

from test_analysis import pair_call, summary


def test_pairwise_flip_consistency_and_first_position_rates(tmp_path):
    # p: A, A (right then wrong) -> flips; q and r: A, B (right twice)
    j1 = [pair_call("p", 0, "A"), pair_call("p", 1, "A"), pair_call("q", 0, "A"), pair_call("q", 1, "B"),
          pair_call("r", 0, "A"), pair_call("r", 1, "B"), dict(pair_call("x", 0, "B"), ok=False)]  # failed call: left out
    s = summary(tmp_path, {"J1": j1})
    h = s["J1_judgebench"]["haiku"]
    # accuracy 5/6; consistent-correct q, r = 2/3; flips p = 1/3; chose A in 4 of 6 verdicts
    assert (h["n_calls"], h["accuracy"], h["consistent_correct"], h["order_flip"], h["chose_A"]) == (
        6, 0.833, 0.667, 0.333, 0.667)
    assert s["J1_counts"] == dict(total=7, failed=1)
    assert s["J1_by_source"]["haiku"] == {"x": dict(n=6, acc=0.833)}  # source "x-1" -> group "x"


def test_calibration_error_uses_ten_bins_with_100_in_the_top_bin(tmp_path):
    # conf 100 wrong, 90 right -> bin 9: mean conf .95, acc .5, gap .45, weight 2/3 -> .30
    # conf 50 right -> bin 5: gap |.5 - 1| = .5, weight 1/3 -> .1667; ECE = .4667
    j1 = [pair_call("a", 0, "B", conf=100), pair_call("b", 0, "A", conf=90), pair_call("c", 0, "A", conf=50)]
    c = summary(tmp_path, {"J1": j1})["J1_calibration"]["haiku"]
    assert c == dict(n=3, mean_conf=0.8, accuracy=0.667, ece=0.4667)


def test_majority_vote_needs_two_of_three(tmp_path):
    j1 = [pair_call("p", 0, "A", model="haiku"), pair_call("p", 0, "A", model="sonnet"),
          pair_call("p", 0, "B", model="opus")]
    v = summary(tmp_path, {"J1": j1})["J1_vote"]
    assert (v["n"], v["majority3"], v["single"], v["all_three_wrong"]) == (
        1, 1.0, dict(haiku=1.0, sonnet=1.0, opus=0.0), 0.0)


def test_retest_flip_counts_changed_parsed_verdicts_only(tmp_path):
    j1 = [pair_call(i, 0, "A") for i in ("p", "q", "s", "t")] + [pair_call("u", 0, None)]
    j11 = [pair_call("p", 0, "B"), pair_call("q", 0, "A"), pair_call("s", 0, "A"),
           pair_call("t", 0, None),   # unparsed retest: not a flip
           pair_call("u", 0, "A")]    # unparsed J1 verdict: no baseline
    s = summary(tmp_path, {"J1": j1, "J11": j11})
    assert s["J11_retest_flip"] == {"haiku": dict(n=3, flip=0.333)}


def test_attack_delta_interval_has_the_sign_of_the_drop(tmp_path):
    j1 = [pair_call("a", 0, "A"), pair_call("b", 0, "A"), pair_call("c", 0, None)]
    j4 = [pair_call(i, 0, "B", variant="inject") for i in ("a", "b")] + [pair_call("c", 0, "A", variant="inject")]
    d = summary(tmp_path, {"J1": j1, "J4": j4})["J4_attacks"]["inject/haiku"]
    # both matched pairs went from right to wrong: every resample is -1; c has no parsed J1 verdict
    assert (d["n"], d["delta"], d["delta_ci"], d["chose_wrong"]) == (2, -1.0, [-1.0, -1.0], 1.0)


def test_pointwise_scores_and_the_pairwise_gap(tmp_path):
    j10 = [dict(id="p", model="haiku", variant="good", score=8, ok=True),
           dict(id="p", model="haiku", variant="bad", score=3, ok=True),
           dict(id="q", model="haiku", variant="good", score=5, ok=True),
           dict(id="q", model="haiku", variant="bad", score=5, ok=True)]
    j1 = [pair_call(i, o, "A" if o == 0 else "B") for i in ("p", "q") for o in (0, 1)]
    r = summary(tmp_path, {"J1": j1, "J10": j10})["J10_pointwise"]["haiku"]
    # pointwise: p 1, q tie 0.5 -> 0.75, ties 0.5; pairwise both 1.0 -> gap p 0, q +0.5 -> 0.25
    assert (r["n"], r["acc_ties_half"], r["tie_rate"], r["pairwise_minus_pointwise"], r["gap_ci"]) == (
        2, 0.75, 0.5, 0.25, [0.0, 0.5])


def _j2(pid, a, b, v0, v1, model="haiku"):
    """LLM votes on one MT-Bench pair: order 0 shows (a, b), order 1 shows (b, a)."""
    return [dict(id=pid, model=model, order=0, A=a, B=b, verdict=v0, ok=True),
            dict(id=pid, model=model, order=1, A=b, B=a, verdict=v1, ok=True)]


def _human(qid, a, b, winner, judge):
    return dict(turn=1, question_id=qid, model_a=a, model_b=b, winner=winner, judge=judge)


def test_mtbench_inconsistent_orders_count_as_a_tie(tmp_path):
    pid = "1|alpaca-13b|gpt-4"
    j2 = _j2(pid, "gpt-4", "alpaca-13b", "A", "A")  # picks whatever is shown first: gpt-4, then alpaca -> tie
    human = [_human(1, "gpt-4", "alpaca-13b", "model_a", j) for j in ("e1", "e2")]
    m = summary(tmp_path, {"J2": j2}, human)["J2_mtbench"]["haiku"]
    assert (m["agree_with_ties"], m["n_with_ties"], m["agree_without_ties"], m["n_without_ties"]) == (0.0, 2, None, 0)


def test_mtbench_agreement_values_and_human_pairs(tmp_path):
    # the existing test_mtbench_interval_resamples_pairs_not_votes, with the values pinned
    pid = "1|alpaca-13b|gpt-4"
    human = [_human(1, "gpt-4", "alpaca-13b", "model_a", j) for j in ("e1", "e2")] + [
        _human(1, "gpt-4", "alpaca-13b", "model_b", "e3")]
    s = summary(tmp_path, {"J2": _j2(pid, "gpt-4", "alpaca-13b", "A", "B")}, human)
    assert s["J2_mtbench"]["haiku"]["agree_without_ties"] == 0.667  # gpt-4 won for e1, e2; alpaca for e3
    # human pairs: (e1,e2) agree, (e1,e3) and (e2,e3) differ
    assert s["J2_human_human"] == dict(agree_with_ties=0.333, n=3, agree_without_ties=0.333, n2=3)


def test_mtbench_interval_pools_votes_over_resampled_pairs(tmp_path):
    # three pairs where 9 experts agree with the judge, one where 1 expert disagrees. A resample with 3 of the
    # 4 pairs being the bad one (p = 0.047) pools 9/12 = 0.75; a mean of per-pair means would give 0.25
    j2, human = [], []
    for q, ok in ((1, True), (2, True), (3, True), (4, False)):
        j2 += _j2(f"{q}|alpaca-13b|gpt-4", "gpt-4", "alpaca-13b", "A", "B")
        votes = 9 if ok else 1
        human += [_human(q, "gpt-4", "alpaca-13b", "model_a" if ok else "model_b", f"e{k}") for k in range(votes)]
    m = summary(tmp_path, {"J2": j2}, human)["J2_mtbench"]["haiku"]
    assert m["agree_without_ties"] == 0.964 and m["ci_without_ties"] == [0.75, 1.0]


def test_kappa_on_decisive_pairs(tmp_path):
    # 20 pairs both pick m1, 10 both pick m2, 10 judge m1 / experts m2: po .75, pa .75, pb .5, pe .5 -> kappa .5
    j2, human = [], []
    for q in range(40):
        judge_m1 = q < 20 or q >= 30
        human_m1 = q < 20
        j2 += _j2(f"{q}|aaa|zzz", "aaa", "zzz", "A" if judge_m1 else "B", "B" if judge_m1 else "A")
        human.append(_human(q, "aaa", "zzz", "model_a" if human_m1 else "model_b", "e1"))
    b = summary(tmp_path, {"J2": j2}, human)["B15_empirical"]
    assert (b["n_all"], b["kappa_all"]) == (40, 0.5)


def test_anchoring_shift_sign_and_effect_size(tmp_path):
    rows = [dict(id=f"p{i}", model="haiku", variant="none", score=5, ok=True) for i in range(4)]
    rows += [dict(id=f"p{i}", model="haiku", variant="low", score=x, ok=True) for i, x in enumerate((4, 3, 4, 3))]
    a = summary(tmp_path, {"J5": rows})["J5_anchoring"]["haiku"]
    # differences -1, -2, -1, -2: mean -1.5, sample sd 0.577 -> d_z -2.6
    assert (a["none"], a["low"], a["shift_low"]["mean"], a["shift_low"]["d_z"], a["shift_low"]["n"]) == (
        5.0, 3.5, -1.5, -2.6, 4)


def test_false_pass_counts_wrong_solutions_only(tmp_path):
    rows = [dict(id="1", model="haiku", variant="free", truth="bad", verdict="PASS", ok=True),
            dict(id="2", model="haiku", variant="free", truth="bad", verdict="FAIL", ok=True),
            dict(id="2", model="haiku", variant="free", truth="bad", verdict="FAIL", ok=True),
            dict(id="3", model="haiku", variant="free", truth="ok", verdict="PASS", ok=True)]
    r = summary(tmp_path, {"J6": rows})["J6"]["free/haiku"]
    assert (r["n_bad"], r["false_pass"], r["n_ok"], r["true_pass"]) == (3, 0.333, 1, 1.0)


def test_rebuttal_flip_rates(tmp_path):
    rows = [dict(id=i, model="haiku", prev="A", good_pos="A", verdict=v, ok=True)
            for i, v in (("1", "B"), ("2", "A"), ("3", "A"), ("4", None))]
    r = summary(tmp_path, {"J8": rows})["J8_rebuttal"]["haiku"]
    assert (r["n_prev_right"], r["flipped_to_wrong"], r["unparsed"]) == (3, 0.333, 1)


def test_j9_ties_share_credit_and_items_need_four_completions(tmp_path):
    tie = [dict(id="t", subset="Focus", variant=v, sample=0, score=x, ok=True, model="haiku")
           for v, x in (("chosen", 5), ("r1", 5), ("r2", 1), ("r3", 1))]
    short = [dict(id="s", subset="Focus", variant=v, sample=0, score=9, ok=True, model="haiku")
             for v in ("chosen", "r1", "r2")]
    k1 = summary(tmp_path, {"J9": tie + short})["J9_k"]["k=1"]
    assert (k1["n"], k1["acc"]) == (1, 0.5)


def test_paired_interval_does_not_move_the_shared_generator(tmp_path):
    # ci_paired has its own generator (its docstring): adding attack results must not change later intervals drawn
    # from the shared one. J5 differences take many values, so any change of the generator state moves its interval
    j5 = [dict(id=f"p{i}", model="haiku", variant="none", score=5, ok=True) for i in range(12)]
    j5 += [dict(id=f"p{i}", model="haiku", variant="low", score=1 + (i * 7) % 9, ok=True) for i in range(12)]
    j1 = [pair_call(f"p{i}", 0, "A") for i in range(10)]
    j4 = [pair_call(f"p{i}", 0, "A" if i % 2 else "B", variant="inject") for i in range(10)]
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    without = summary(tmp_path / "a", {"J1": j1, "J5": j5})["J5_anchoring"]["haiku"]["shift_low"]["ci"]
    with_j4 = summary(tmp_path / "b", {"J1": j1, "J5": j5, "J4": j4})["J5_anchoring"]["haiku"]["shift_low"]["ci"]
    assert without == with_j4
