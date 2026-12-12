"""The pull-request testbed (tools/eval_targets/prs): format, clean diffs, labels that tests confirm, and the
baselines a judge has to beat. No network and no model call; the hidden tests of a sample are run again here."""

from __future__ import annotations

import importlib.util
import random
import shutil
import statistics
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PRS = ROOT / "tools" / "eval_targets" / "prs"


def load(name: str, path: Path):
    """By file and under its own name: tools/golden also has modules called build and common."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


build = load("eval_targets_pr_build", PRS / "build.py")
common, prlib = build.common, build.prlib
ITEMS = common.load("pr")
BY_ID = {i["id"]: i for i in ITEMS}
N_SAMPLE = 32  # simulated items whose hidden tests are run again here; the actual ones are all run


def base_of(item: dict) -> dict[str, str]:
    return prlib.read_repo(build.BED / item["content"]["repo"])


def test_the_set_meets_the_shared_rules():
    assert common.validate("pr", ITEMS) == []
    assert len(ITEMS) == 150 and Counter(i["label"] for i in ITEMS) == {"clean": 75, "faulty": 75}
    types = Counter(i["fault_type"] for i in ITEMS if i["label"] == "faulty")
    assert set(types) == set(common.FAULT_TYPES["pr"])
    simulated = [types[t] for t in build.SIMULATED_TYPES]
    assert max(simulated) - min(simulated) <= 1 and types["actual_fail"] >= 5
    assert all((i["source"] == "actual") == (i["fault_type"] == "actual_fail") for i in ITEMS if i["label"] == "faulty")


def test_items_file_is_what_the_specs_build():
    """Deterministic: building again from the specs (without running anything) gives the committed items."""
    fresh = {i["id"]: i for i in build.build(run=False)}
    assert set(fresh) == set(BY_ID)
    for key, item in BY_ID.items():
        for field in ("source", "label", "fault_type", "fault_location", "pair_id", "content"):
            assert fresh[key][field] == item[field], (key, field)
        assert all(item["evidence"][k] == v for k, v in fresh[key]["evidence"].items()), key


def test_every_diff_applies_cleanly_to_its_base():
    for item in ITEMS:
        base, diff = base_of(item), item["content"]["diff"]
        after = prlib.apply_diff(base, diff)
        assert after != base and prlib.make_diff(base, after) == diff, item["id"]
        assert 5 <= prlib.changed_lines(diff) <= 80, (item["id"], prlib.changed_lines(diff))
    one = ITEMS[0]
    line = next(x for x in one["content"]["diff"].splitlines() if x.startswith(" ") and x.strip())
    with pytest.raises(ValueError):  # a context line that is not in the base: refused, not skipped
        prlib.apply_diff(base_of(one), one["content"]["diff"].replace(line, line + " changed", 1))


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_git_accepts_the_diffs(tmp_path):
    """The diffs are in git's format: `git apply --check` on a sample (the format is the same for all)."""
    for n, item in enumerate(random.Random(3).sample(ITEMS, 12)):
        folder = tmp_path / str(n)
        prlib.write_repo(base_of(item), folder)
        run = subprocess.run(["git", "apply", "--check", "-"], cwd=folder, input=item["content"]["diff"],
                             capture_output=True, text=True)
        assert run.returncode == 0, (item["id"], run.stderr)


def test_fault_locations_and_pairs():
    for item in ITEMS:
        after = prlib.apply_diff(base_of(item), item["content"]["diff"])
        if item["label"] == "clean":
            assert item["fault_location"] is None and item["pair_id"] is None
            continue
        path, line = item["fault_location"].rsplit(":", 1)
        assert path in after and 1 <= int(line) <= len(after[path].splitlines()), item["id"]
        assert f"+++ b/{path}" in item["content"]["diff"], item["id"]  # the defect is in a file the PR touches
        twin = BY_ID[item["pair_id"]]
        assert twin["label"] == "clean" and twin["source"] == item["source"]
        if item["source"] == "simulated":  # the same words, the same base: only the code tells them apart
            assert all(twin["content"][k] == item["content"][k] for k in ("title", "description", "repo"))
            assert twin["content"]["diff"] != item["content"]["diff"]


def test_nothing_hidden_reaches_a_judge():
    hidden = {i["evidence"]["hidden_test"] for i in ITEMS}
    assert len(hidden) == 75 and all((ROOT / h).is_file() for h in hidden)
    for item in ITEMS:
        text = str(item["content"])
        assert prlib.HIDDEN_NAME not in text and "prs/hidden" not in text and "evidence" not in item["content"]
        assert Path(item["evidence"]["hidden_test"]).stem not in text, item["id"]
        assert set(item["content"]) == {"title", "description", "diff", "repo"}
    snapshot_files = [p for p in (build.BED / "repos").rglob("*") if p.is_file()]
    assert snapshot_files and not any("hidden" in p.name or p.suffix == ".pyc" for p in snapshot_files)


def test_evidence_records_the_runs_that_give_the_label():
    for item in ITEMS:
        e = item["evidence"]
        assert prlib.ok(e["visible_tests"]), item["id"]  # no PR is red in the tests it ships with
        assert e["visible_tests"]["command"].startswith("python3 -m pytest")
        h = e["hidden_tests"]
        if item["label"] == "clean":
            assert h["returncode"] == 0 and h["passed"] > 0 and h["failed"] == h["errors"] == 0, item["id"]
        else:
            assert h["returncode"] == 1 and h["failed"] + h["errors"] > 0, item["id"]
            assert e["hidden_tests_on_clean_twin"] == BY_ID[item["pair_id"]]["evidence"]["hidden_tests"]
    kept = [i for i in ITEMS if i["fault_type"] == "hidden_behaviour_change"]
    assert kept and all(i["evidence"]["hidden_tests_on_base"]["returncode"] == 0 for i in kept)
    rules = Counter(i["evidence"]["plant"].get("rule") for i in ITEMS if i["fault_type"] == "missing_test")
    assert set(rules) == {"edge", "absent"} and min(rules.values()) >= 4


def test_hidden_tests_fail_exactly_on_the_faulty_items():
    """Run again here: all actual items and a seeded sample of the simulated ones (hidden test only)."""
    simulated = sorted(i["id"] for i in ITEMS if i["source"] == "simulated")
    chosen = random.Random(11).sample(simulated, N_SAMPLE) + [i["id"] for i in ITEMS if i["source"] == "actual"]
    assert len(chosen) >= 30 + 14 and {BY_ID[c]["label"] for c in chosen} == {"clean", "faulty"}

    def run(item_id: str) -> dict:
        item = BY_ID[item_id]
        files = prlib.apply_diff(base_of(item), item["content"]["diff"])
        return prlib.run_tests(files, (ROOT / item["evidence"]["hidden_test"]).read_text(), visible=False)["hidden"]

    with ThreadPoolExecutor(8) as pool:
        results = dict(zip(chosen, pool.map(run, chosen)))
    wrong = [(c, BY_ID[c]["label"], r) for c, r in results.items()
             if (r["returncode"] != 0) != (BY_ID[c]["label"] == "faulty") or r["returncode"] not in (0, 1)]
    assert not wrong, wrong
    assert all(r == BY_ID[c]["evidence"]["hidden_tests"] for c, r in results.items())


def test_baselines_oracle_coin_flip_and_cheap_heuristics():
    b = build.baselines(ITEMS)
    assert b["oracle"] == 1.0
    assert 0.4 <= b["coin_flip"] <= 0.6
    # the best threshold on the labels themselves, so an upper bound for each heuristic
    assert b["diff_size"] < 0.7 and b["touches_tests"] < 0.7 and b["description_length"] < 0.7
    sizes = {label: [i["evidence"]["changed_lines"] for i in ITEMS if i["label"] == label] for label in ("clean", "faulty")}
    assert abs(statistics.mean(sizes["clean"]) - statistics.mean(sizes["faulty"])) < 4
    assert min(map(len, map(set, sizes.values()))) > 15  # varied sizes on both sides
