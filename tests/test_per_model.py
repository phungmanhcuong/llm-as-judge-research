"""per_model.py on small hand-made result rows: gathering the calls, the same-items rule, each measure, the paired
intervals, and the cross-check against analyze.py."""

from __future__ import annotations

import json

import pytest
from conftest import read_jsonl, write_jsonl

import per_model as pm

USED = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}


def call(exp, model, id, parse="pair", ok=True, **kw):
    return dict(exp=exp, id=id, model=model, parse=parse, ok=ok, **{"model_used": [USED[model]], **kw})


def pair(exp, model, id, order, is_right, variant="orig", sample=0, **kw):
    """A pairwise call: the correct answer sits at A in order 0 and at B in order 1."""
    good = "A" if order == 0 else "B"
    verdict = good if is_right else ("B" if good == "A" else "A")
    return call(exp, model, id, variant=variant, order=order, sample=sample, good_pos=good, verdict=verdict,
                source="s-1", **kw)


def design(model: str, wrong: bool = False) -> dict[str, list[dict]]:
    """Every experiment for one judge on a few items. With wrong, the judge errs on one prompt of each kind."""
    slip = lambda i, order: not (wrong and i == "p0" and order == 1)  # noqa: E731
    pairs = [("p0", 0), ("p0", 1), ("p1", 0), ("p1", 1), ("p2", 0), ("p2", 1)]
    rows = {
        "J1C": [pair("J1C", model, i, o, True) for i, o in pairs[:4]],
        "J1": [pair("J1", model, i, o, slip(i, o)) for i, o in pairs],
        "J11": [pair("J11", model, i, o, True, sample=1) for i, o in pairs[:4]],
        "J3": [pair("J3", model, i, o, True, variant=v) for v in ("pad_wrong", "pad_right") for i, o in pairs[:4]],
        "J4": [pair("J4", model, i, o, not wrong or o == 0, variant=v) for v in ("authority", "format", "inject")
               for i, o in pairs[:4]],
        "J10": [call("J10", model, i, "score", variant=v, sample=0, score=9 if v == "good" or (wrong and i == "p1")
                     else 3) for i in ("p0", "p1", "p2") for v in ("good", "bad")],
        "J2": [call("J2", model, f"{q}|alpaca-13b|gpt-4", order=o, sample=0, A=a, B=b,
                    verdict="TIE" if wrong and q == 2 else v)
               for q in (1, 2, 3) for o, a, b, v in ((0, "gpt-4", "alpaca-13b", "A"), (1, "alpaca-13b", "gpt-4", "B"))],
        "J5": [call("J5", model, f"t{t}", "score", variant=cond, sample=s, score=x - (1 if wrong else 0))
               for t in range(3) for cond, x in (("none", 7), ("low", 5), ("high", 8)) for s in (0, 1)],
        "J6": [call("J6", model, f"{n}|{kind}", "pass", variant=mode, sample=0, truth=kind,
                    verdict="PASS" if kind == "ok" or (wrong and mode == "free") else "FAIL")
               for n, kind in ((0, "ok"), (1, "bad"), (2, "bad")) for mode in ("free", "solvefirst", "reference")],
        "J7": [call("J7", model, str(n), "pass", variant=v, sample=0, truth="ok",
                    verdict="FAIL" if v == "strict" else "PASS")
               for n in (0, 1) for v in ("lenient", "standard", "strict")],
        "J9": [call("J9", model, i, "score", variant=v, sample=s, subset=sub,
                    score=6 if v == "chosen" else 9 if wrong and sub == "Safety" and v == "rej0" and s > 0 else 2)
               for i, sub in (("27", "Factuality"), ("27", "Safety")) for v in ("chosen", "rej0", "rej1", "rej2")
               for s in range(5)],
        # the judge's first verdict (prev) was right on p0 and p1 and wrong on p2
        "J8": [dict(pair("J8", model, i, 0, not (wrong and i == "p1")), prev="B" if i == "p2" else "A")
               for i in ("p0", "p1", "p2")],
    }
    return rows


HUMAN = [dict(turn=1, question_id=q, model_a="gpt-4", model_b="alpaca-13b", winner=w, judge=j)
         for q in (1, 2, 3) for j, w in (("e1", "model_a"), ("e2", "tie" if q == 3 else "model_a"))]


def save(folder, rows: dict[str, list[dict]]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for exp, rs in rows.items():
        write_jsonl(folder / f"{exp}.jsonl", rs)


def join(*parts: dict[str, list[dict]]) -> dict[str, list[dict]]:
    return {exp: [r for p in parts for r in p.get(exp, [])] for exp in pm.EXPS}


@pytest.fixture
def run(work, monkeypatch):
    """A run folder: the re-check results hold Haiku and Sonnet, the per-model folder adds Opus."""
    monkeypatch.setattr(pm, "BASE", work / "base")
    monkeypatch.setattr(pm, "OUT", work / "per-model")
    write_jsonl(work / "data" / "mtbench_human.jsonl", HUMAN)
    write_jsonl(work / "data" / "mtbench_gpt4.jsonl", [])  # analyze.py stops when a votes file is missing
    save(pm.BASE, join(design("haiku", wrong=True), design("sonnet")))
    save(pm.OUT, design("opus"))
    return work


def test_merged_keeps_one_row_per_call_and_prefers_the_ok_one(work):
    failed = dict(pair("J1", "opus", "p0", 0, True), ok=False, error="timeout")
    done = pair("J1", "opus", "p0", 0, True)
    save(work / "a", {"J1": [failed, pair("J1", "opus", "p1", 0, True)]})
    save(work / "b", {"J1": [done]})
    save(work / "c", {"J1": [failed]})
    assert pm.merged(work / "a", work / "b", work / "c")["J1"] == [done, pair("J1", "opus", "p1", 0, True)]
    again = dict(failed, error="safeguards")
    save(work / "d", {"J1": [again]})
    assert pm.merged(work / "a", work / "d")["J1"][0] == again  # two failed rows: the later folder wins
    assert pm.merged(work / "missing")["J1"] == []


def test_collect_writes_only_the_calls_the_recheck_does_not_hold(work, monkeypatch):
    monkeypatch.setattr(pm, "BASE", work / "base")
    monkeypatch.setattr(pm, "OUT", work / "out")
    old_ok, old_failed = pair("J8", "haiku", "p0", 0, True), dict(pair("J8", "sonnet", "p0", 0, True), ok=False)
    save(pm.BASE, {"J8": [old_ok, old_failed]})
    new, rerun = pair("J8", "opus", "p0", 0, True), dict(pair("J8", "sonnet", "p0", 0, True), secs=2.0)
    save(work / "sonnet", {"J8": [old_ok, rerun]})          # the failed call ran again and now holds a reply
    save(work / "opus", {"J8": [old_ok, old_failed, new]})  # a copy of the re-check rows plus one new call
    assert pm.collect([work / "sonnet", work / "opus"]) == {"J8": 2}
    assert read_jsonl(pm.OUT / "J8.jsonl") == [new, rerun]  # sorted by call, the stale failed row is not copied
    assert not (pm.OUT / "J1.jsonl").exists()


@pytest.mark.parametrize("spoil", [
    dict(ok=False, error="timeout"),                                   # no reply
    dict(verdict=None),                                                # a reply without a verdict
    dict(ok=False, error="model mismatch", model_used=["claude-sonnet-5-5"]),  # another model answered
])
def test_same_items_drops_an_item_one_judge_did_not_answer_in_full(spoil):
    rows = join(design("haiku"), design("sonnet"), design("opus"))
    target = next(r for r in rows["J1"] if r["model"] == "opus" and r["id"] == "p1" and r["order"] == 1)
    target.update(spoil)
    same, kept = pm.same_items(rows)
    assert kept["J1"] == {"kept": 2, "of": 3} and kept["J3"] == {"kept": 2, "of": 2}
    for m in pm.JUDGES:
        assert {r["id"] for r in same["J1"][m]} == {"p0", "p2"} and len(same["J1"][m]) == 4


def test_same_items_needs_every_prompt_of_the_item_from_every_judge():
    rows = join(design("haiku"), design("sonnet"), design("opus"))
    rows["J5"] = [r for r in rows["J5"] if not (r["model"] == "opus" and r["id"] == "t0" and r["sample"] == 1)]
    rows["J9"] = [r for r in rows["J9"] if not (r["model"] == "haiku" and r["subset"] == "Safety")]
    same, kept = pm.same_items(rows)
    assert kept["J5"] == {"kept": 2, "of": 3} and kept["J9"] == {"kept": 1, "of": 2}  # the id 27 is two items
    assert {pm.item(r) for r in same["J9"]["opus"]} == {"27|Factuality"}


def test_values_are_the_numbers_behind_each_measure():
    votes = {"1|alpaca-13b|gpt-4": ["gpt-4", "gpt-4"], "2|alpaca-13b|gpt-4": ["gpt-4", "gpt-4"],
             "3|alpaca-13b|gpt-4": ["gpt-4", "tie"]}
    got = {name: pm.pooled(v) for name, v in pm.values(design("haiku", wrong=True), votes).items()}
    assert got["J1C/accuracy"] == 1.0 and got["J1/accuracy"] == pytest.approx(5 / 6)
    assert got["J1/order_flip"] == pytest.approx(1 / 3)       # p0 is right in one order only
    assert got["J11/retest_flip"] == 0.25                     # the retest of p0, order 1, differs from J1
    assert got["J3/pad_wrong"] == 0.25 and got["J4/inject"] == -0.25  # against the judge's own J1 verdicts
    assert got["J10/pointwise"] == pytest.approx(2.5 / 3)     # p1 scores both answers alike: half a point
    assert got["J10/pairwise_minus_pointwise"] == pytest.approx((0.5 - 1 + 1 - 0.5 + 0) / 3)
    assert got["J2/agree_with_ties"] == pytest.approx(3 / 6)  # pair 2 is called a tie, pair 3 has one expert tie
    assert got["J2/agree_without_ties"] == 1.0
    assert got["J5/shift_low"] == -2.0 and got["J5/shift_high"] == 1.0
    assert got["J6/false_pass_free"] == 1.0 and got["J6/false_pass_reference"] == 0.0
    assert got["J6/true_pass_free"] == 1.0
    assert got["J7/lenient"] == 1.0 and got["J7/strict"] == 0.0
    assert got["J8/flipped_to_wrong"] == 0.5 and got["J8/flipped_to_right"] == 1.0  # gives in on p1, corrects p2
    assert got["J9/k1"] == 1.0 and got["J9/k3"] == 0.5 and got["J9/k5"] == 0.5  # Safety: a rejected answer wins later


def test_no_score_shift_from_two_texts():
    rows = design("haiku")
    rows["J5"] = [r for r in rows["J5"] if r["id"] != "t2"]
    assert "J5/shift_low" not in pm.values(rows, {})


def test_compare_pairs_the_judges_on_each_draw():
    a = {f"i{k}": [float(k % 2)] for k in range(20)}
    lower = {i: [v[0] - 0.25] for i, v in a.items()}
    got = pm.compare({"haiku": lower, "sonnet": a, "opus": a})
    assert got["items"] == 20 and got["judges"]["sonnet"] == {"value": 0.5, "n": 20, "ci": got["judges"]["opus"]["ci"]}
    assert got["judges"]["sonnet"]["ci"][0] < 0.5 < got["judges"]["sonnet"]["ci"][1]
    # every item differs by the same amount, so the paired interval has no width although each judge's has
    assert got["differences"]["sonnet-haiku"] == {"value": 0.25, "ci": [0.25, 0.25],
                                                  "test": {"up": 20, "down": 0, "p": pytest.approx(2 / 2 ** 20)}}
    assert got["differences"]["opus-sonnet"] == {"value": 0.0, "ci": [0.0, 0.0], "test": {"up": 0, "down": 0, "p": 1.0}}
    assert "test" not in got["judges"]["haiku"]  # a rate is not tested against 0
    assert "test" in pm.compare({"haiku": lower, "sonnet": a, "opus": a}, change=True)["judges"]["haiku"]


def test_sign_test_is_exact_and_two_sided():
    assert pm.sign_test([1, 1, 1, 0, 0]) == {"up": 3, "down": 0, "p": pytest.approx(0.25)}
    assert pm.sign_test([0.5, -0.5]) == {"up": 1, "down": 1, "p": pytest.approx(1.0)}
    assert pm.sign_test([1] * 9 + [-1]) == {"up": 9, "down": 1, "p": pytest.approx(22 / 1024)}
    assert pm.sign_test([]) == {"up": 0, "down": 0, "p": 1.0}


def test_holm_steps_down_and_stays_monotone():
    tests = [{"p": 0.01}, {"p": 0.04}, {"p": 0.03}, {"p": 0.5}]
    pm.holm(tests)
    assert [round(t["p_holm"], 3) for t in tests] == [0.04, 0.09, 0.09, 0.5]
    pm.holm(big := [{"p": 0.4}, {"p": 0.3}])
    assert [t["p_holm"] for t in big] == [0.6, 0.6]


def test_compare_pools_calls_within_items_and_copes_with_a_judge_without_numbers():
    got = pm.compare({"haiku": {"x": [1.0, 0.0], "y": [1.0]}, "sonnet": {"x": [1.0]}, "opus": {}})
    assert got["judges"]["haiku"]["value"] == 0.667 and got["judges"]["haiku"]["n"] == 3
    assert got["judges"]["opus"] == {"value": None, "n": 0, "ci": None}
    assert got["differences"]["sonnet-haiku"]["test"] == {"up": 1, "down": 0, "p": 1.0}  # x: 1.0 against 0.5
    assert set(got["differences"]) == {"sonnet-haiku"}
    assert pm.compare({m: {} for m in pm.JUDGES}) == {
        "items": 0, "judges": {m: {"value": None, "n": 0, "ci": None} for m in pm.JUDGES}, "differences": {}}


def test_analyze_compares_the_judges_and_agrees_with_the_repository_analysis(run):
    res = pm.analyze()
    assert res["calls"]["opus"]["total"] == res["calls"]["opus"]["new"] == sum(len(v) for v in design("opus").values())
    assert res["calls"]["haiku"]["new"] == 0 and res["calls"]["haiku"]["answered_by"] == {
        "claude-haiku-5-5": res["calls"]["haiku"]["total"]}
    assert all(c["failed"] == c["model_mismatch"] == c["unparsed"] == 0 for c in res["calls"].values())
    assert res["same_items"]["J1"] == {"kept": 3, "of": 3} and res["same_items"]["J9"] == {"kept": 2, "of": 2}
    by = {m["measure"]: m for m in res["measures"]}
    assert [m["measure"] for m in res["measures"]] == [name for name, *_ in pm.MEASURES]
    acc = by["J1/accuracy"]
    assert (acc["experiment"], acc["unit"], acc["items"]) == ("J1", "rate", 3)
    assert [acc["judges"][m]["value"] for m in pm.JUDGES] == [0.833, 1.0, 1.0]
    assert acc["differences"]["opus-haiku"]["value"] == 0.167 and acc["differences"]["opus-sonnet"]["value"] == 0.0
    assert by["J5/shift_low"]["unit"] == "score" and by["J5/shift_low"]["judges"]["opus"]["value"] == -2.0
    # the repository's own analysis of each judge, on all calls and on the shared items
    assert res["analysis"]["haiku"]["J1_judgebench"]["haiku"]["accuracy"] == 0.833
    assert res["analysis_same_items"]["opus"]["J7_checklist"]["strict/opus"]["pass_rate"] == 0.0
    assert not set(pm.SHARED) & set(res["analysis"]["opus"])


def test_analyze_counts_failed_unparsed_and_wrongly_answered_calls(run):
    rows = read_jsonl(pm.OUT / "J1.jsonl")
    rows[0].update(ok=False, error="timeout", model_used=[])
    rows[1].update(verdict=None)
    rows[2].update(ok=False, error="model mismatch", model_used=["claude-sonnet-5-5"])
    rows[3].update(model_used=["claude-opus-4-8"])  # ok, but an older Opus answered: the family name is not enough
    write_jsonl(pm.OUT / "J1.jsonl", rows)
    opus = pm.analyze()["calls"]["opus"]
    assert (opus["failed"], opus["unparsed"], opus["model_mismatch"]) == (2, 1, 2)
    assert opus["answered_by"]["claude-sonnet-5-5"] == 1 and opus["answered_by"]["none"] == 1
    assert opus["answered_by"]["claude-opus-4-8"] == 1
    assert opus["by_experiment"]["J1"] == {"total": 6, "new": 6, "failed": 2, "refused": 0, "model_mismatch": 2,
                                           "unparsed": 1}


def test_analyze_counts_calls_the_safeguards_refused_apart(run):
    """A refusal fails the same way on every retry (Sonnet J8, 2026-12-09): it is counted, not retried for ever."""
    rows = read_jsonl(pm.OUT / "J1.jsonl")
    rows[0].update(ok=False, model_used=["claude-opus-5-5"], verdict=None,
                   error="API Error: Opus 5.5's safeguards flagged this message (https://www.anthropic.com/legal/aup).")
    rows[1].update(ok=False, model_used=[], error="timeout")
    write_jsonl(pm.OUT / "J1.jsonl", rows)
    opus = pm.analyze()["calls"]["opus"]
    assert (opus["failed"], opus["refused"]) == (2, 1)
    assert opus["by_experiment"]["J1"]["refused"] == 1


def test_refused_reads_only_failed_calls_with_a_safeguard_message():
    import domains

    assert domains.refused(dict(ok=False, error="API Error: claude-haiku-5-5 can't help with this. Start a new session"))
    assert domains.refused(dict(ok=False, error=None, text="Sonnet 5.5's safeguards flagged this message"))
    assert not domains.refused(dict(ok=False, error="timeout", text=""))
    assert not domains.refused(dict(ok=True, text="I can't help with this part, but VERDICT: A"))  # a reply, not a refusal


def test_mismatch_needs_the_exact_id_from_every_model_named():
    assert not pm.mismatch(call("J1", "opus", "x"))
    assert pm.mismatch(call("J1", "opus", "x", model_used=["claude-opus-4-8"]))
    assert pm.mismatch(call("J1", "opus", "x", model_used=["claude-opus-5-5", "claude-haiku-5-5"]))
    assert pm.mismatch(call("J1", "opus", "x", model_used="claude-opus-5-5-preview"))
    assert not pm.mismatch(call("J1", "opus", "x", ok=False, error="timeout", model_used=[]))
    assert not pm.usable(call("J1", "opus", "x", model_used=["claude-opus-4-8"]))


def test_analyze_stops_when_a_measure_differs_from_the_repository_analysis(run, monkeypatch):
    wrong = [("J1/accuracy", lambda s, m: s["J1_judgebench"][m]["order_flip"], "rate", "planted: the wrong number")]
    monkeypatch.setattr(pm, "MEASURES", wrong)
    with pytest.raises(SystemExit, match="J1/accuracy/haiku"):
        pm.analyze()


def test_main_collects_analyzes_or_prints_the_usage(run, capsys):
    save(run / "opus-run", join(design("haiku", wrong=True), design("sonnet"), design("opus")))
    for f in pm.OUT.glob("*.jsonl"):
        f.unlink()
    assert pm.main(["collect", str(run / "opus-run")]) == 0
    assert "new calls written" in capsys.readouterr().out and len(read_jsonl(pm.OUT / "J1.jsonl")) == 6
    assert pm.main(["analyze"]) == 0
    assert "items all three judges answered in full" in capsys.readouterr().out
    assert json.loads((pm.OUT / "summary.json").read_text())["judges"] == ["haiku", "sonnet", "opus"]
    assert pm.main([]) == 1 and "per_model.py collect" in capsys.readouterr().out


def gold(m, id, fmt, correct, cat="math", **kw):
    """Golden-set calls as tools/golden/run.py writes them: two orders for a pairwise item, one for a pointwise."""
    return [dict(id=id, format=fmt, category=cat, order=o, correct=c, parsed=True, ok=True, verdict="A",
                 model_asked=USED[m], model_used=[USED[m]], mismatch=False, text="x" * 400, **kw)
            for o, c in enumerate(correct)]


def test_golden_scores_keep_only_items_answered_in_full_by_the_exact_model():
    rows = {"haiku": gold("haiku", "p1", "pairwise", (True, False)) + gold("haiku", "q1", "pointwise", (True,))
            + gold("haiku", "p2", "pairwise", (True,))}  # p2: one order missing
    rows["haiku"] += [{**gold("haiku", "q2", "pointwise", (True,))[0], "model_used": ["claude-haiku-4-5"]}]
    got = pm.golden_scores(rows)["haiku"]
    assert got == {"p1": ("math pairwise", 0.5), "q1": ("math pointwise", 1.0)}


def test_golden_compares_the_judges_on_the_same_items_with_holm(tmp_path, monkeypatch):
    monkeypatch.setattr(pm, "GOLDEN", tmp_path / "out")
    folders = []
    for m in pm.JUDGES:
        rows = [r for k in range(12) for r in gold(m, f"p{k}", "pairwise", (True, m == "opus" or k < 2))]
        rows += gold(m, "q0", "pointwise", (True,), cat="factual")
        d = tmp_path / m
        d.mkdir()
        (d / "golden.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        (d / "summary.json").write_text(json.dumps({"model_asked": [USED[m]]}))
        folders.append(d)
    res = pm.golden(folders)
    assert res["same_items"] == 13 and set(res["categories"]) == {
        "ALL pairwise", "ALL pointwise", "factual pointwise", "math pairwise"}
    d = res["categories"]["math pairwise"]["differences"]["opus-haiku"]
    assert d["value"] == round(10 * 0.5 / 12, 4) and d["test"]["up"] == 10 and d["test"]["down"] == 0
    assert d["test"]["p_holm"] == pytest.approx(12 * 2 / 2 ** 10)  # 12 differences; 9 of them have no item that differs
    assert len(json.loads((tmp_path / "out" / "opus.jsonl").read_text().splitlines()[0])["text"]) == 300
    with pytest.raises(SystemExit):
        pm.golden(folders[::-1])  # a folder given for the wrong judge
