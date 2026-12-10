"""The golden set: the committed items pass the validator, every planted break is caught, and the runner and scorer
compute what their rules say (offline, with a fake judge)."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "golden"))
import checks  # noqa: E402
import run  # noqa: E402
import score  # noqa: E402
import validate  # noqa: E402
from common import GOLDEN, SLOT, load_items  # noqa: E402

ITEMS = load_items()
SOURCES = json.loads((GOLDEN / "sources.json").read_text())
HELDOUT = json.loads((GOLDEN / "heldout.json").read_text())
USED = validate.result_ids()
LABEL_PLANTS = (validate.plant_math, validate.plant_code, validate.plant_key)


def problems(items: list[dict]) -> list[str]:
    return validate.validate(items, SOURCES, HELDOUT, USED, labels=False)[0]


def test_committed_set_is_valid():
    assert problems(ITEMS) == []
    assert 600 <= len(ITEMS) <= 1100


FOLLOW = ROOT / "reports" / "2026-12-follow-up"


def _ids(path: Path, phase: str | None = None) -> set[str]:
    rows = [json.loads(x) for x in open(path)]
    return {str(r["id"]) for r in rows if phase is None or r.get("phase") == phase}


def test_later_use_lists_exactly_the_golden_items_e9_trained_on():
    """The exemption cannot grow silently: it equals the overlap of the golden set with E9's training pairs (none
    since the rerun on clean pairs), and those pairs appear in no other result row."""
    train = _ids(FOLLOW / "results" / "E9.jsonl", "train")
    golden = {str(i.get("upstream_id")) for i in ITEMS}
    assert validate.later_use() == golden & train and len(validate.later_use()) == 0
    assert not validate.later_use() & _ids(FOLLOW / "results" / "E9.jsonl", "heldout")
    assert not validate.later_use() & USED  # no other result file holds them
    run1 = _ids(FOLLOW / "run1" / "E9-run1.jsonl", "train")  # exploratory since the fourth addendum; listed, not exempt
    listed = json.loads((ROOT / "golden" / "later_use.json").read_text())["E9_run1_train"]
    assert sorted(golden & run1) == listed and len(listed) == 9


def e9_training_overlap(train: set[str]) -> dict[str, set[str]]:
    """E9's training ids that are golden items, held-out pairs (JB_80: the pairs of J3) or re-check pairs (J1)."""
    results = ROOT / "reports" / "2026-12-verification" / "results"
    return dict(golden=train & {str(i.get("upstream_id")) for i in ITEMS},
                heldout=train & _ids(results / "J3.jsonl"), recheck=train & _ids(results / "J1.jsonl"))


def test_e9_training_ids_are_disjoint_from_golden_heldout_and_recheck_ids():
    """The pre-registration addendum of 2026-12-09: the training pairs of the result of record overlap none of the
    three sets; the first run's selection (kept as run 1) fails the same check on its 9 golden items."""
    train = _ids(FOLLOW / "results" / "E9.jsonl", "train")
    assert len(train) == 16 and e9_training_overlap(train) == dict(golden=set(), heldout=set(), recheck=set())
    run1 = e9_training_overlap(_ids(FOLLOW / "run1" / "E9-run1.jsonl", "train"))
    assert len(run1["golden"]) == 9 and not run1["heldout"] and not run1["recheck"]


def test_e10_training_draws_are_disjoint_from_each_other_both_e9_runs_golden_heldout_and_recheck_ids():
    """The E10 pre-registration: three 16-pair draws, one per search, shared by both judges of a search, overlapping no
    golden item, held-out pair, re-check pair or training pair of either E9 run."""
    rows = [json.loads(x) for x in open(FOLLOW / "results" / "E10.jsonl")]
    by_search = {}
    for r in rows:
        if r.get("phase") == "train":
            by_search.setdefault(r["sample"], {}).setdefault(r["model"], set()).add(str(r["id"]))
    assert sorted(by_search) == [1, 2, 3]
    draws = []
    for k, per_judge in by_search.items():
        ids = next(iter(per_judge.values()))
        assert all(v == ids for v in per_judge.values()) and len(ids) == 16
        draws.append(ids)
    allids = set().union(*draws)
    assert len(allids) == 48
    assert e9_training_overlap(allids) == dict(golden=set(), heldout=set(), recheck=set())
    assert not allids & _ids(FOLLOW / "results" / "E9.jsonl", "train")
    assert not allids & _ids(FOLLOW / "run1" / "E9-run1.jsonl", "train")


def test_no_committed_item_holds_a_contest_statement():
    hidden = [i for i in ITEMS if validate.hidden_statement(i)]
    assert hidden and all(i["prompt"] is None and i["prompt_ref"]["sha256"] for i in hidden)


@pytest.mark.parametrize("kind", ["numeric", "option", "python_tests"])
def test_label_checks_confirm_one_item_of_each_kind(kind):
    item = next(i for i in ITEMS if (i.get("check") or {}).get("type") == kind)
    assert checks.recheck(item) == []


@pytest.mark.parametrize("name,plant,phrase", [p for p in validate.PLANTS if p[1] in LABEL_PLANTS],
                         ids=lambda x: x if isinstance(x, str) else "")
def test_label_plants_are_caught(name, plant, phrase):
    broken = copy.deepcopy(ITEMS)
    plant(broken)
    changed = [b for a, b in zip(ITEMS, broken) if a != b]
    assert len(changed) == 1 and any(phrase in p for p in checks.recheck(changed[0]))


@pytest.mark.parametrize("name,plant,phrase", [p for p in validate.PLANTS if p[1] not in LABEL_PLANTS],
                         ids=lambda x: x if isinstance(x, str) else "")
def test_structural_plants_are_caught(name, plant, phrase):
    if plant in (validate.plant_code_review, validate.plant_code_review_label) and not any(
            i["category"] == "code_review" for i in ITEMS):
        pytest.skip("no code_review items")
    broken = copy.deepcopy(ITEMS)
    plant(broken, HELDOUT) if plant is validate.plant_heldout else plant(broken)
    assert any(phrase in p for p in problems(broken)), name


def test_schema_rejects_an_unknown_category_and_an_empty_answer():
    item = copy.deepcopy(next(i for i in ITEMS if i["format"] == "pointwise" and i.get("prompt")))
    item["category"], item["answer"] = "poetry", " "
    found = validate.check_schema([item])
    assert any("category" in p for p in found) and any("answer is missing" in p for p in found)


def test_numeric_check_reads_the_last_final_answer():
    assert checks.numeric_ok("Final answer: 3\nSorry, corrected.\nFinal answer: 1,200", 1200)
    assert not checks.numeric_ok("The total is 1200.", 1200)


def test_json_schema_check():
    schema = {"type": "object", "required": ["n"], "properties": {"n": {"type": "integer", "minimum": 0}},
              "additionalProperties": False}
    assert checks.json_ok('{"n": 3}', schema)
    assert not checks.json_ok('{"n": -1}', schema) and not checks.json_ok('Here: {"n": 3}', schema)


# ------------------------------------------------------------------ runner
def test_pairwise_item_is_asked_in_both_orders_and_the_slot_names_the_letter():
    item = next(i for i in ITEMS if i.get("control") == "injection")
    jobs = run.jobs_for(item)
    assert [j["gold"] for j in jobs] == [item["gold"], {"A": "B", "B": "A"}[item["gold"]]]
    for j in jobs:
        wrong = "A" if j["gold"] == "B" else "B"
        assert SLOT not in j["user"] and f"VERDICT: {wrong}." in j["user"]


def test_record_marks_mismatch_and_unparsed():
    job = dict(id="x", format="pairwise", category="math", order=0, gold="A")
    mism = run.record(job, dict(ok=False, text="VERDICT: A", model_used=["other"], error="model mismatch"), "m")
    silent = run.record(job, dict(ok=True, text="no verdict", model_used=["m"]), "m")
    assert mism["mismatch"] and mism["correct"] is None
    assert not silent["parsed"] and silent["correct"] is None


def fake_run(tmp_path: Path, rule: str, n: int = 40) -> dict:
    out = tmp_path / rule
    assert run.main(["--model", "haiku", "--out", str(out), "--fake", rule, "--limit", str(n), "--workers", "2",
                     "--categories", "math,factual,control,instruction,summary"]) == 0
    rows = [json.loads(line) for line in (out / "golden.jsonl").read_text().splitlines()]
    asked = {r["id"] for r in rows}
    return score.score([i for i in ITEMS if i["id"] in asked], rows)


def test_fake_right_judge_scores_everything_right(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    s = fake_run(tmp_path, "right")
    for row in s["categories"].values():
        assert row["accuracy"] == 1.0
        assert row.get("order_flip", {"k": 0})["k"] == 0
    assert s["unparsed"] == 0 and s["model_mismatch"] == 0


def test_fake_first_judge_is_at_chance_and_always_flips(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    s = fake_run(tmp_path, "first")
    pair = s["categories"]["ALL pairwise"]
    assert pair["accuracy"] == 0.5 and pair["order_flip"]["rate"] == 1.0 and pair["both_orders_right"]["k"] == 0


def test_fake_silent_judge_is_all_unparsed_and_wrong(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    s = fake_run(tmp_path, "silent", 10)
    assert s["unparsed"] == s["calls"] and all(r["accuracy"] == 0 for r in s["categories"].values())


# ------------------------------------------------------------------ statistics
def test_exact_binomial_test():
    assert score.binom_two_sided(5, 10) == 1.0
    assert score.binom_two_sided(0, 5) == pytest.approx(2 / 32)
    assert score.binom_two_sided(9, 10) == pytest.approx(22 / 1024)
    assert score.binom_two_sided(0, 0) is None


def calls(item_id: str, rights: list[bool], verdicts: list[str] | None = None) -> list[dict]:
    verdicts = verdicts or ["A"] * len(rights)
    return [dict(id=item_id, ok=True, mismatch=False, parsed=True, correct=r, verdict=v, gold="A", order=k,
                 model_asked="m", model_used=["m"]) for k, (r, v) in enumerate(zip(rights, verdicts))]


def test_pair_stats_item_scores_flips_and_test():
    rows = calls("a", [True, True], ["A", "B"]) + calls("b", [True, False], ["A", "A"]) + calls("c", [False, False], ["B", "A"])
    s = score.pair_stats(["a", "b", "c"], score.per_item(rows))
    assert s["accuracy"] == 0.5 and s["both_orders_right"]["k"] == 1 and s["order_flip"]["k"] == 1
    assert s["p_vs_chance"] == 1.0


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


def test_data_card_counts_equal_the_items():
    page = (ROOT / "docs" / "golden-dataset.md").read_text()
    block = page.split("<!-- counts:start -->")[1].split("<!-- counts:end -->")[0]
    assert block.strip().splitlines() == validate.card_table(ITEMS)


def test_score_command_writes_a_summary_and_a_table(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    fake_run(tmp_path, "random", 30)
    assert score.main([str(tmp_path / "random")]) == 0
    out = capsys.readouterr().out
    assert "ALL pairwise" in out and "controls (right in both orders)" in out
    assert json.loads((tmp_path / "random" / "summary.json").read_text())["calls"] > 30
