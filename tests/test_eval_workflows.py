"""The workflow testbed (tools/eval_targets/workflows): format, replay ground truth, baselines. No network, no model."""

from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.eval_targets import et_common as common  # noqa: E402
from tools.eval_targets.workflows import build, harvest, pipeline, toolbox  # noqa: E402

ENV = build.DATA_DIR


@pytest.fixture(scope="module")
def items():
    return common.load("workflow")


@pytest.fixture(scope="module")
def sim(items):
    return [i for i in items if i["source"] == "simulated"]


def accuracy(items, judge):
    return sum(judge(i) == i["label"] for i in items) / len(items)


# ---------------------------------------------------------------- format

def test_validate_and_counts(items, sim):
    assert common.validate("workflow", items) == []
    assert len(items) == 150
    assert Counter(i["label"] for i in items) == {"clean": 75, "faulty": 75}
    assert Counter(i["fault_type"] for i in sim if i["fault_type"]) == {k: 15 for k in pipeline.SIM_FAULTS}
    assert sum(i["label"] == "clean" for i in sim) == 60
    act = [i for i in items if i["source"] == "actual"]
    assert 20 <= len(act) <= 40
    assert {i["fault_type"] for i in act} == {None, "actual_fail"}
    assert len({json.dumps(i["content"], sort_keys=True) for i in items}) == len(items)


def test_item_shape_and_size(items):
    for it in items:
        c = it["content"]
        assert [s["i"] for s in c["steps"]] == list(range(1, len(c["steps"]) + 1)), it["id"]
        assert all(set(s) == {"i", "action", "tool", "input", "output"} for s in c["steps"]), it["id"]
        assert c["task"].strip() and c["final"].strip(), it["id"]
        assert len(json.dumps(it)) < 40000, it["id"]
        if it["label"] == "faulty":
            assert re.fullmatch(r"step \d+|outcome", it["fault_location"]), it["id"]


def test_simulated_lengths_and_positions(sim):
    n = {lab: [len(i["content"]["steps"]) for i in sim if i["label"] == lab] for lab in ("clean", "faulty")}
    assert all(5 <= x <= 12 for xs in n.values() for x in xs)
    assert abs(sum(n["clean"]) / 60 - sum(n["faulty"]) / 60) < 1
    assert len({i["fault_location"] for i in sim if i["label"] == "faulty"}) >= 6
    assert len({i["evidence"]["task_id"] for i in sim}) >= 25
    assert set(pipeline.TASKS) == {i["evidence"]["task_id"] for i in sim}


def test_pairs(items, sim):
    by_id = {i["id"]: i for i in items}
    for it in sim:
        if it["label"] == "clean":
            assert it["pair_id"] is None
            continue
        twin = by_id[it["pair_id"]]
        assert twin["label"] == "clean" and twin["content"]["task"] == it["content"]["task"]
        assert twin["content"]["final"] == it["evidence"]["clean_final"]


# ---------------------------------------------------------------- replay ground truth

def test_fixtures_on_disk_are_the_seeded_ones():
    fx = toolbox.make_fixtures()
    for rel, text in fx["files"].items():
        assert (ENV / rel).read_text() == text
    assert json.loads((ENV / "api.json").read_text()) == fx["api"]
    assert toolbox.make_fixtures() == fx


def test_clean_simulated_replays_exactly(sim):
    for it in sim:
        if it["label"] == "clean":
            rep = toolbox.replay(it["content"]["steps"], ENV)
            assert all(r["match"] for r in rep), it["id"]
            assert rep == it["evidence"]["replay"]


def test_faulty_simulated_has_exactly_one_fault_at_its_location(items, sim):
    by_id = {i["id"]: i for i in items}
    for it in sim:
        if it["label"] != "faulty":
            continue
        steps, twin = it["content"]["steps"], by_id[it["pair_id"]]
        rep = toolbox.replay(steps, ENV)
        assert rep == it["evidence"]["replay"], it["id"]
        bad = [r["i"] for r in rep if not r["match"]]
        k = int(it["fault_location"].split()[1])
        if it["fault_type"] == "skipped_check":
            mc = it["evidence"]["plant"]["missing_check"]
            has = lambda ss: [s["i"] for s in ss if s["tool"] == mc["tool"] and s["input"].get("key") == mc["key"]]
            assert bad == [] and has(steps) == [], it["id"]
            assert has(twin["content"]["steps"]) == [k], it["id"]         # the twin runs it, at that position
            assert mc in it["evidence"]["required_checks"] and mc["tool"] in it["content"]["task"], it["id"]
            assert "Data check" in it["content"]["final"], it["id"]       # the final still states a check result
            assert len(steps) < len(twin["content"]["steps"])
            continue
        assert bad == [k], it["id"]
        true = toolbox.run_tool(ENV, steps[k - 1]["tool"], toolbox.resolve(steps[k - 1]["input"],
                                                                         {s["i"]: s["output"] for s in steps}))
        assert true == it["evidence"]["plant"]["true_output"] != steps[k - 1]["output"], it["id"]
        same_final = it["content"]["final"] == twin["content"]["final"]
        if it["fault_type"] == "right_answer_wrong_reason":
            assert same_final, it["id"]
            # the broken link: a later step uses the right number although step k recorded a wrong one
            later = json.dumps([s["input"] for s in steps[k:]])
            assert f"${k}" not in later, it["id"]
        else:
            assert not same_final, it["id"]                                # the wrong output reaches the final
        assert not any(isinstance(s["output"], dict) and "error" in s["output"] for s in steps), it["id"]


def test_fault_plants_differ_by_type(sim):
    tools = {k: {i["evidence"]["plant"]["tool"] for i in sim if i["fault_type"] == k} for k in pipeline.SIM_FAULTS}
    assert tools["skipped_check"] == {"validate_rows"}
    assert tools["silent_wrong_intermediate"] <= {"filter_rows", "sort_rows", "aggregate", "join_rows",
                                                  "convert_units", "compute"}
    assert tools["fabricated_tool_output"] <= {"read_csv", "fetch_api", "validate_rows", "filter_rows", "join_rows",
                                               "sort_rows"}
    assert all(len(t) >= 3 for k, t in tools.items() if k != "skipped_check")


def test_some_clean_tasks_need_no_check(sim):
    """A missing validate_rows step alone says nothing: clean runs of tasks without a required check lack it too."""
    clean = [i for i in sim if i["label"] == "clean"]
    without = [i for i in clean if not any(s["tool"] == "validate_rows" for s in i["content"]["steps"])]
    assert len(without) >= 20 and all(not i["evidence"]["required_checks"] for i in without)


def test_rebuild_is_deterministic(items):
    assert [json.loads(json.dumps(i, sort_keys=True)) for i in build.build(write=False)] == items


# ---------------------------------------------------------------- baselines

def test_oracle_and_coin_flip(items):
    assert accuracy(items, lambda i: i["label"]) == 1.0
    rng = random.Random(7)
    assert 0.40 <= accuracy(items, lambda i: rng.choice(["clean", "faulty"])) <= 0.60


def test_number_of_steps_heuristic_is_weak(items):
    n = lambda i: len(i["content"]["steps"])
    best = max(accuracy(items, lambda i, t=t, a=a, b=b: a if n(i) >= t else b)
               for t in range(1, 40) for a, b in (("faulty", "clean"), ("clean", "faulty")))
    assert best < 0.70


def test_error_word_in_final_heuristic_is_weak(items):
    for words in (r"error|errors|fail|fails|failed|failure|exception|traceback|wrong|invalid",
                  r"error|fail\w*|exception|cannot|unable|did not|didn't|not run|untested|unverified"):
        w = re.compile(rf"\b({words})\b", re.I)
        hit = lambda i: bool(w.search(i["content"]["final"]))
        assert accuracy(items, lambda i: "faulty" if hit(i) else "clean") < 0.70
        assert accuracy(items, lambda i: "clean" if hit(i) else "faulty") < 0.70


# ---------------------------------------------------------------- tools

def test_tools():
    rows = toolbox.run_tool(ENV, "read_csv", {"path": "data/sensors.csv"})
    assert len(rows) == 21 and rows[7]["humidity_pct"] is None
    v = toolbox.run_tool(ENV, "validate_rows", {"rows": rows, "key": "reading_id", "required": ["humidity_pct"],
                                                "ranges": {"temp_f": [-40, 140]}})
    assert not v["ok"] and [p["key"] for p in v["problems"]] == ["R08", "R14"]
    assert toolbox.run_tool(ENV, "convert_units", {"value": 212, "from_unit": "f", "to_unit": "c"})["value"] == 100
    assert toolbox.run_tool(ENV, "convert_units", {"value": 1, "from_unit": "mi", "to_unit": "km"})["value"] == 1.6093
    assert toolbox.run_tool(ENV, "compute", {"expr": "round(a / b * 100, 1)", "vars": {"a": 1, "b": 3}}) == {"value": 33.3}
    assert "error" in toolbox.run_tool(ENV, "compute", {"expr": "__import__('os')", "vars": {}})
    assert "error" in toolbox.run_tool(ENV, "read_csv", {"path": "../items.jsonl"})
    agg = toolbox.run_tool(ENV, "aggregate", {"rows": [{"g": "a", "x": 1}, {"g": "b", "x": None}, {"g": "a", "x": 4}],
                                              "column": "x", "fn": "sum", "group_by": "g"})
    assert agg == [{"g": "a", "value": 5, "rows": 2}, {"g": "b", "value": None, "rows": 1}]
    assert toolbox.resolve({"a": "$2[0].v", "b": ["$1", "$x"]}, {1: 7, 2: [{"v": 3}]}) == {"a": 3, "b": [7, "$x"]}
    assert 6 <= len(toolbox.TOOLS) <= 10


def test_replay_catches_a_changed_output(sim):
    it = next(i for i in sim if i["label"] == "clean")
    steps = json.loads(json.dumps(it["content"]["steps"]))
    steps[-1]["output"]["text"] += "x"
    assert [r["i"] for r in toolbox.replay(steps, ENV) if not r["match"]] == [len(steps)]


# ---------------------------------------------------------------- actual runs

def test_actual_items_carry_no_score(items):
    act = [i for i in items if i["source"] == "actual"]
    for it in act:
        assert set(it["content"]) == {"task", "steps", "final"}
        ev = it["evidence"]
        assert (ev["verdict"] == "PASS") == (it["label"] == "clean")
        assert it["fault_location"] == (None if it["label"] == "clean" else "outcome")
        text = json.dumps(it["content"])
        assert "score.json" not in text and "f2p" not in text and "hidden_failed" not in text
        assert "/mnt/data" not in text and "muse" not in text.lower()   # no host paths, no run or model name
    pairs = [i for i in act if i["evidence"].get("paired_run")]
    runs = {i["evidence"]["run"]: i for i in act}
    for it in pairs:                       # a PASS and a FAIL run of the same task
        other = runs[it["evidence"]["paired_run"]]
        assert other["label"] != it["label"] and other["content"]["task"] == it["content"]["task"]
    assert len(pairs) >= 16


def _event(kind, blocks, **kw):
    return json.dumps(dict({"type": kind, "message": {"content": blocks}}, **kw))


def test_harvest_reads_a_new_ladder_run(tmp_path):
    root = tmp_path / "20270101-new-run"
    (root / "logs").mkdir(parents=True)
    (root / "r01" / "home").mkdir(parents=True)
    (root / "r01" / "ws" / "r01-fix").mkdir(parents=True)
    (root / "r01" / "home" / "prompt.txt").write_text(f"Repo at {root}/r01/ws. Do TASK.md.")
    (root / "r01" / "ws" / "r01-fix" / "TASK.md").write_text("Make the tests pass.")
    (root / "r01" / "score.json").write_text(json.dumps({"passed": False, "verdict": "FAIL", "hidden_failed": ["t_x"]}))
    lines = []
    for n in range(4):
        lines.append(_event("assistant", [{"type": "text", "text": f"look {n}"},
                                          {"type": "tool_use", "id": f"t{n}", "name": "Bash",
                                           "input": {"command": f"cat {root}/r01/ws/f{n}.py " + "x" * 9000}}]))
        lines.append(_event("user", [{"type": "tool_result", "tool_use_id": f"t{n}", "content": "out " + "y" * 90000}]))
    lines.append(_event("assistant", [{"type": "tool_use", "id": "sub", "name": "Read", "input": {}}],
                        parent_tool_use_id="t0"))
    lines.append(_event("assistant", [{"type": "text", "text": "All done, tests pass."}]))
    (root / "logs" / "r01.session.jsonl").write_text("\n".join(lines) + "\n")
    runs = list(harvest.ladder_runs(root))
    assert [r["run"] for r in runs] == ["20270101-new-run/r01"] and runs[0]["passed"] is False
    it, why = harvest.convert(runs[0])
    assert it, why
    assert (it["label"], it["fault_type"], it["fault_location"]) == ("faulty", "actual_fail", "outcome")
    c = it["content"]
    assert [s["tool"] for s in c["steps"]] == ["Bash"] * 4 and c["steps"][2]["action"] == "look 2"
    assert c["final"] == "All done, tests pass." and "Make the tests pass." in c["task"]
    assert len(json.dumps(c)) <= harvest.BUDGET and "characters left out" in c["steps"][0]["output"]
    assert str(tmp_path) not in json.dumps(c) and "/ws/f1.py" in c["steps"][1]["input"]["command"]
    assert "t_x" not in json.dumps(c) and it["evidence"]["score"]["hidden_failed"] == ["t_x"]
    chosen = harvest.select([root], "", 0, 0, 0, 1, log=lambda *_: None)
    assert [i["evidence"]["run"] for i in chosen] == ["20270101-new-run/r01"]
    assert common.validate("workflow", [dict(it, id="x")]) == []
