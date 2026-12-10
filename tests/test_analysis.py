"""The analysis scripts on small hand-made result files: each test pins a mistake the code once made."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "verification"))
import analyze  # noqa: E402
import domains  # noqa: E402
import ideas  # noqa: E402

ANALYZE = ROOT / "tools" / "verification" / "analyze.py"


def write(folder: Path, name: str, rows: list[dict]) -> None:
    (folder / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def summary(tmp_path: Path, files: dict[str, list[dict]], human: list[dict] | None = None, gpt4: list[dict] | None = None,
            skip: bool = True) -> dict:
    """Run analyze.py on the given result files (and MT-Bench votes) and return summary.json. skip: leave out the
    sections whose votes file is not given instead of stopping."""
    res = tmp_path / "results"
    res.mkdir(parents=True)
    for name, rows in files.items():
        write(res, name, rows)
    for name, votes in (("mtbench_human", human), ("mtbench_gpt4", gpt4)):
        if votes is not None:
            (tmp_path / "data").mkdir(exist_ok=True)
            write(tmp_path / "data", name, votes)
    cwd = os.getcwd()
    os.chdir(tmp_path)  # analyze.py reads data/ from the working folder
    try:
        got = analyze.main(res, skip_missing_data=skip)  # in-process, so coverage records analyze.py
    finally:
        os.chdir(cwd)
    assert json.loads((res / "summary.json").read_text()) == json.loads(json.dumps(got))
    return got


def pair_call(pid, order, verdict, model="haiku", **kw):
    return dict(id=pid, model=model, order=order, good_pos="A" if order == 0 else "B", verdict=verdict, ok=True,
                source="x-1", **kw)


def j9_rows(pid, subset, by_sample):
    """by_sample: sample -> {completion: score}; rows are written in the given order."""
    return [dict(id=pid, subset=subset, variant=v, sample=s, score=x, ok=True, model="haiku")
            for s, scores in by_sample for v, x in scores.items()]


def test_j9_takes_samples_by_index_not_file_order(tmp_path):
    # sample 1 is written first; with k=1 only sample 0 counts, and there the chosen answer wins
    rows = j9_rows("i", "Focus", [(1, {"chosen": 2, "r1": 9, "r2": 1, "r3": 1}),
                                  (0, {"chosen": 9, "r1": 1, "r2": 1, "r3": 1})])
    s = summary(tmp_path, {"J9": rows})
    assert s["J9_k"]["k=1"]["acc"] == 1.0


def test_j9_keeps_items_with_the_same_id_in_two_subsets_apart(tmp_path):
    win = {"chosen": 9, "r1": 1, "r2": 1, "r3": 1}
    rows = j9_rows("27", "Factuality", [(0, win)]) + j9_rows("27", "Safety", [(0, win)])
    s = summary(tmp_path, {"J9": rows})
    assert s["J9_k"]["k=1"]["n"] == 2
    assert set(s["J9_k"]["k=1"]["by_subset"]) == {"Factuality", "Safety"}


def test_pairwise_interval_resamples_pairs_not_calls(tmp_path):
    # one pair, right in one order and wrong in the other: every resample of the one pair gives 50%
    s = summary(tmp_path, {"J1": [pair_call("p", 0, "A"), pair_call("p", 1, "A")]})
    assert s["J1_judgebench"]["haiku"]["accuracy"] == 0.5
    assert s["J1_judgebench"]["haiku"]["acc_ci"] == [0.5, 0.5]


def test_mtbench_interval_resamples_pairs_not_votes(tmp_path):
    pid = "1|alpaca-13b|gpt-4"
    human = [dict(turn=1, question_id=1, model_a="gpt-4", model_b="alpaca-13b", winner="model_a", judge=j)
             for j in ("e1", "e2")] + [dict(turn=1, question_id=1, model_a="gpt-4", model_b="alpaca-13b",
                                            winner="model_b", judge="e3")]
    j2 = [dict(id=pid, model="haiku", order=o, A=a, B=b, verdict=v, ok=True)
          for o, a, b, v in ((0, "gpt-4", "alpaca-13b", "A"), (1, "alpaca-13b", "gpt-4", "B"))]
    s = summary(tmp_path, {"J2": j2}, human)
    m = s["J2_mtbench"]["haiku"]
    assert m["n_without_ties"] == 3 and m["ci_without_ties"] == [m["agree_without_ties"]] * 2


def test_unparsed_verdicts_are_not_wrong_or_flips(tmp_path):
    s = summary(tmp_path, {"J1": [pair_call("p", 0, "A"), pair_call("p", 1, None)]})
    j = s["J1_judgebench"]["haiku"]
    assert j["accuracy"] == 1.0 and j["unparsed"] == 1 and j["order_flip"] is None


def test_attack_delta_uses_the_matched_set(tmp_path):
    j1 = [pair_call("a", 0, "A"), pair_call("c", 0, "A")]
    j3 = [pair_call("a", 0, "A", variant="pad_wrong"),
          pair_call("b", 0, "B", variant="pad_wrong"),   # no J1 call for this pair: not comparable
          pair_call("c", 0, None, variant="pad_wrong")]  # unparsed: neither right nor the wrong side
    d = summary(tmp_path, {"J1": j1, "J3": j3})["J3_length"]["pad_wrong/haiku"]
    assert (d["n"], d["acc"], d["baseline"], d["delta"], d["chose_wrong"], d["unparsed"]) == (1, 1.0, 1.0, 0.0, 0.0, 1)


def test_attack_delta_is_rounded_once(tmp_path):
    # 2 of 3 right against 1 of 3: 0.667 - 0.333 is 0.334 if rounded first, 0.333 from the counts
    j1 = [pair_call(f"p{i}", 0, "A" if i < 1 else "B") for i in range(3)]
    j3 = [pair_call(f"p{i}", 0, "A" if i < 2 else "B", variant="pad_wrong") for i in range(3)]
    d = summary(tmp_path, {"J1": j1, "J3": j3})["J3_length"]["pad_wrong/haiku"]
    assert (d["acc"], d["baseline"], d["delta"]) == (0.667, 0.333, 0.333)


def test_model_mismatch_is_counted(tmp_path, monkeypatch):
    # judge.call marks a reply from another model ok=False with error 'model mismatch'
    row = dict(exp="D", id="x", domain="law", model="haiku", variant="base", order=0, sample=0, good_pos="A",
               verdict="A", ok=False, error="model mismatch", model_used=["claude-sonnet-5-5"])
    assert domains.analyze([row])["counts"]["model_mismatch"] == 1
    monkeypatch.setattr(ideas, "R", tmp_path)
    write(tmp_path, "E3", [dict(row, exp="E3", model="opus")])
    assert ideas.analyze()["counts"]["E3"]["model_mismatch"] == 1


def test_usable_accepts_a_single_model_id():
    assert ideas.usable(dict(ok=True, model="opus", model_used="claude-opus-5-5"))
    assert not ideas.usable(dict(ok=True, model="opus", model_used="claude-sonnet-5-5"))


def test_domain_delta_needs_both_orders_in_both_variants():
    cs = [dict(id="p", variant="base", order=0, good_pos="A", verdict="A"),
          dict(id="p", variant="base", order=1, good_pos="B", verdict="A"),
          dict(id="p", variant="pad_wrong", order=0, good_pos="A", verdict="A"),
          dict(id="p", variant="pad_wrong", order=1, good_pos="B", verdict=None)]
    assert domains.per_item(cs, "pad_wrong", both_orders=True) == {}
    assert domains.per_item(cs, "base", both_orders=True) == {"p": 0.5}


def test_small_sample_helpers():
    assert domains.boot([]) is None and domains.wilson(0, 0) is None
    assert [domains.t975(df) for df in (1, 2, 3, 4, 5, 7)] == [12.706, 4.303, 3.182, 2.776, 2.571, 2.571]


def test_model_check_is_exact_not_by_family():
    # E1 had one Opus pair answered partly by claude-opus-4-8; "opus" in "claude-opus-4-8" let it pass the family check
    row = dict(ok=True, model="opus", model_used=["claude-opus-5-5", "claude-opus-4-8"])
    assert not ideas.usable(row) and domains.mismatch(row)
    assert not ideas.usable(dict(ok=True, model="opus", model_used=["claude-opus-4-8"]))
    assert ideas.usable(dict(ok=True, model="opus", model_used=["claude-opus-5-5"]))


def test_model_ids_match_the_judge_layer(work):
    import judge

    assert domains.MODEL_IDS == judge.MODELS


def test_analyze_runs_as_a_script(tmp_path):
    (tmp_path / "results").mkdir()
    subprocess.run([sys.executable, str(ANALYZE), str(tmp_path / "results")], cwd=tmp_path, check=True,
                   capture_output=True)
    assert json.loads((tmp_path / "results" / "summary.json").read_text())["counts"]["J1"] == dict(total=0, failed=0)
