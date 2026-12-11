"""Build the pull-request testbed: 150 PRs (75 clean, 75 faulty) whose labels come from tests that were run.

    python3 tools/eval_targets/prs/build.py             # rebuild items.jsonl (applies every diff, runs every test)
    python3 tools/eval_targets/prs/build.py --snapshot  # also re-create the history snapshots from git

Output: reports/2026-12-eval-targets/testbeds/pr/items.jsonl (format: tools/eval_targets/common.py) beside the base
snapshots in reports/2026-12-eval-targets/testbeds/pr/repos/<name>/. A judge sees `content` only: title,
description, diff (unified, against content.repo) and the repo path.

Sources
  simulated  A pair spec (spec_*.py) holds one change in two versions on the same base snapshot: the clean version
             (a refactor, a speed-up, a docstring, a small feature with tests) and a copy with one defect. Both carry
             the same title and description, so the text alone does not separate them. The faulty item's pair_id
             names its clean twin.
  actual     Real defects from this repository's history (spec_actual.py): the pre-fix code shown as a PR (faulty,
             fault_type actual_fail) and the fix commit shown as a PR (clean). pair_id of the faulty item names the
             fix item.

Label rules (checked for every item on every build; a violation stops the build)
  1. The diff is applied to a temporary copy of its base snapshot and `python3 -m pytest -q tests` (the visible
     tests, including tests the PR adds) must pass: for clean AND faulty items. A faulty PR is never red in its own
     tests. A snapshot from history that had no tests yet counts as passing (0 tests).
  2. Every pair has one hidden test file (tools/eval_targets/prs/hidden/test_<key>.py; never in `content`, never in
     a snapshot). It is copied into the temporary copy and run alone.
       clean   the hidden test passes.
       faulty  the hidden test fails (at least one failed or errored test).
  3. Where the change claims to keep behaviour (the spec says base_ok=True: refactors, speed-ups) the hidden test
     must also pass on the untouched base, so it pins behaviour the base already had. For new features the base
     result is recorded and not required.
  4. fault types:
       off_by_one, wrong_edge_case, unsafe_input
           the hidden test calls the changed code at the boundary / edge / hostile input and fails.
       hidden_behaviour_change
           title and description say refactor, clean-up or speed-up; the hidden test pins a behaviour of the base
           (it passes on the base) that the faulty diff changes.
       missing_test, rule "edge"
           the description says the change is tested; the PR's own tests pass but do not reach one edge, and the
           hidden test shows the code is wrong there. The clean twin has the edge right and a test for it.
       missing_test, rule "absent"
           the description says the change is tested, the code is right, but the diff carries no test of the new
           behaviour. The hidden test copies the patched tree, breaks the new behaviour (a mutant named in the
           spec) and runs the visible tests: it passes only when they then fail. On the faulty item the mutant
           survives, on the clean twin (same code, with its tests) it is caught.
       actual_fail
           the hidden test is the test added by the fix commit (the lines for this defect).
  5. fault_location is "path:line" of the defect in the file after the diff (for rule "absent": the line of the
     untested new behaviour).

Evidence of every item records the commands, return codes and pass/fail counts of the visible run, the hidden run,
the hidden run on the base and (for faulty items) on the clean twin. Item ids are assigned after a shuffle with a
fixed seed; the build is deterministic and makes no network or model call.
"""

from __future__ import annotations

import argparse
import importlib.util
import random
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))


def _load(name: str, path: Path):
    """Import a file under a name of its own (tools/golden also has a module called common)."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


common = _load("eval_targets_common", HERE.parent / "common.py")
prlib = _load("eval_targets_prlib", HERE / "prlib.py")

BED = common.TESTBEDS / "pr"
REPOS = BED / "repos"
HIDDEN = HERE / "hidden"
SEED = 20261211
SPEC_MODULES = ("spec_judgetools", "spec_textkit", "spec_seqkit", "spec_storekit")
SIMULATED_TYPES = ("off_by_one", "wrong_edge_case", "unsafe_input", "missing_test", "hidden_behaviour_change")
JUDGETOOLS = dict(commit="261e1dd", paths=[
    "tools/verification/stats.py", "tools/verification/verdict.py",
    "tools/golden/common.py", "tools/golden/score.py", "tools/golden/compare.py", "tools/golden/sanitize.py"])

MUTATION_TEST = '''\
"""Are the visible tests able to notice when the new behaviour breaks? Each mutant breaks it in one place."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MUTANTS = {mutants!r}


@pytest.mark.parametrize("path, old, new", MUTANTS)
def test_the_visible_tests_catch_the_mutant(tmp_path, path, old, new):
    copy = tmp_path / "copy"
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("test_zz_hidden.py", "__pycache__", ".pytest_cache"))
    text = (copy / path).read_text()
    assert text.count(old) == 1, "the code under test is not in this tree"
    (copy / path).write_text(text.replace(old, new))
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"], cwd=copy,
                         capture_output=True, text=True)
    assert run.returncode == 1, "the visible tests still pass with the new behaviour broken: it is not tested"
'''


def mutation_hidden(mutants: list[tuple[str, str, str]]) -> str:
    return MUTATION_TEST.format(mutants=[tuple(m) for m in mutants])


def spec_pairs() -> list[dict]:
    out = []
    for name in SPEC_MODULES:
        path = HERE / f"{name}.py"
        if path.exists():
            out += _load(f"eval_targets_{name}", path).PAIRS
    return out


def entries(repos: dict[str, dict[str, str]]) -> list[dict]:
    """Two entries (clean, faulty) per pair spec and per history defect, with their files after the diff."""
    out = []
    for p in spec_pairs():
        base = repos[p["repo"]]
        clean = prlib.apply_ops(base, p["clean"])
        # the faulty version: edits on top of the clean one (`bad`), or its own edits on the base (`faulty`)
        bad = prlib.apply_ops(base, p["faulty"]) if "faulty" in p else prlib.apply_ops(clean, p.get("bad", []))
        for path in p.get("drop", []):  # the faulty version ships without these files' changes
            if path in base:
                bad[path] = base[path]
            else:
                del bad[path]
        if p["kind"] not in SIMULATED_TYPES:
            raise ValueError(f"{p['key']}: unknown kind {p['kind']}")
        rule = p.get("rule", "")
        if (p["kind"] == "missing_test") != (rule in ("edge", "absent")):
            raise ValueError(f"{p['key']}: missing_test needs rule 'edge' or 'absent', other kinds none")
        hidden = mutation_hidden(p["mutants"]) if rule == "absent" else p["hidden"]
        path, snippet = p["loc"]
        shared = dict(pair=p["key"], repo=p["repo"], base=base, title=p["title"], desc=p["desc"], hidden=hidden,
                      source="simulated", base_ok=p.get("base_ok", False))
        out.append(dict(shared, label="clean", fault_type=None, loc=None, files=clean,
                        extra={"change": p.get("change", "feature")}))
        out.append(dict(shared, label="faulty", fault_type=p["kind"], files=bad,
                        loc=f"{path}:{prlib.line_of(bad[path], snippet)}",
                        extra={"plant": dict({"type": p["kind"], "note": p["note"]},
                                             **({"rule": rule} if rule else {}))}))
    actual = _load("eval_targets_spec_actual", HERE / "spec_actual.py").ACTUAL
    for a in actual:
        history = dict(fix_commit=a["fix_commit"], introduced=a["introduced"])
        f, c = a["faulty"], a["clean"]
        shared = dict(pair="actual-" + a["key"], hidden=a["hidden"], source="actual", base_ok=False)
        out.append(dict(shared, repo=c["repo"], base=repos[c["repo"]], title=c["title"], desc=c["desc"],
                        label="clean", fault_type=None, loc=None, files=prlib.apply_ops(repos[c["repo"]], c["ops"]),
                        extra={"history": dict(history, shown="the fix commit, restricted to this defect")}))
        path, snippet = f["loc"]
        files = dict(repos[f["repo"]], **repos[f["to"]])
        out.append(dict(shared, repo=f["repo"], base=repos[f["repo"]], title=f["title"], desc=f["desc"],
                        label="faulty", fault_type="actual_fail", files=files,
                        loc=f"{path}:{prlib.line_of(files[path], snippet)}",
                        extra={"history": dict(history, shown="the pre-fix code, added to a base without it")}))
    return out


def hidden_path(pair: str) -> Path:
    return HIDDEN / f"test_{pair.replace('-', '_')}.py"


def check(e: dict, base_hidden: dict) -> list[str]:
    """Label rules 1-3 for one entry that has its test results."""
    bad = []
    if not prlib.ok(e["visible"]):
        bad.append(f"visible tests do not pass: {e['visible']}")
    h = e["hidden_run"]
    if e["label"] == "clean" and not (h["returncode"] == 0 and h["passed"] > 0):
        bad.append(f"hidden test does not pass on the clean item: {h}")
    if e["label"] == "faulty" and not (h["returncode"] == 1 and h["failed"] + h["errors"] > 0):
        bad.append(f"hidden test does not fail on the faulty item: {h}")
    if e["base_ok"] and base_hidden["returncode"] != 0:
        bad.append(f"hidden test does not pass on the base: {base_hidden}")
    return [f"{e['pair']} ({e['label']}): {b}" for b in bad]


def build(run: bool = True, workers: int = 8) -> list[dict]:
    """The items. With run=False nothing is executed and the evidence has no test results (used to check that
    items.jsonl equals what the specs give)."""
    repos = {p.name: prlib.read_repo(p) for p in sorted(REPOS.iterdir()) if p.is_dir()}
    es = entries(repos)
    order = list(range(len(es)))
    random.Random(SEED).shuffle(order)
    for n, i in enumerate(order, 1):
        es[i]["id"] = f"pr-{n:03d}"
    clean_id = {e["pair"]: e["id"] for e in es if e["label"] == "clean"}
    for e in es:
        e["diff"] = prlib.make_diff(e["base"], e["files"])
        if prlib.apply_diff(e["base"], e["diff"]) != e["files"] or not e["diff"]:
            raise ValueError(f"{e['pair']}: the diff does not reproduce the changed files")
    problems = []
    if run:
        HIDDEN.mkdir(exist_ok=True)
        for e in es:
            hidden_path(e["pair"]).write_text(e["hidden"])
        with ThreadPoolExecutor(workers) as pool:
            results = list(pool.map(lambda e: prlib.run_tests(e["files"], e["hidden"]), es))
            firsts = {e["pair"]: e for e in es if e["label"] == "faulty"}  # the faulty entry carries the PR's base
            on_base = dict(zip(firsts, pool.map(
                lambda e: prlib.run_tests(e["base"], e["hidden"], visible=False)["hidden"], firsts.values())))
        for e, r in zip(es, results):
            e["visible"], e["hidden_run"] = r["visible"], r["hidden"]
            problems += check(e, on_base[e["pair"]])
    twin_run = {e["pair"]: e.get("hidden_run") for e in es if e["label"] == "clean"}
    items = []
    for e in sorted(es, key=lambda e: e["id"]):
        evidence = dict(e["extra"], hidden_test=hidden_path(e["pair"]).relative_to(ROOT).as_posix(),
                        changed_lines=prlib.changed_lines(e["diff"]), touches_tests=prlib.touches_tests(e["diff"]))
        if run:
            evidence.update(visible_tests=e["visible"], hidden_tests=e["hidden_run"],
                            hidden_tests_on_base=on_base[e["pair"]] if e["label"] == "faulty" or e["base_ok"] else None)
            if e["label"] == "faulty":
                evidence["hidden_tests_on_clean_twin"] = twin_run[e["pair"]]
        items.append(dict(id=e["id"], target="pr", source=e["source"], label=e["label"], fault_type=e["fault_type"],
                          fault_location=e["loc"], pair_id=clean_id[e["pair"]] if e["label"] == "faulty" else None,
                          content=dict(title=e["title"], description=e["desc"], diff=e["diff"],
                                       repo=f"repos/{e['repo']}"),
                          evidence=evidence))
    if problems:
        raise SystemExit("label rules broken:\n  " + "\n  ".join(problems))
    return items


# ------------------------------------------------------------------ baselines a judge must beat
def accuracy(items: list[dict], says_faulty) -> float:
    return sum(says_faulty(i) == (i["label"] == "faulty") for i in items) / len(items)


def best_threshold(items: list[dict], value) -> float:
    """The best accuracy any rule "faulty when value >= t" or "faulty when value < t" reaches (t chosen on the labels,
    so this is an upper bound for the heuristic)."""
    best = 0.0
    for t in sorted({value(i) for i in items} | {float("inf")}):
        a = accuracy(items, lambda i: value(i) >= t)
        best = max(best, a, 1 - a)
    return best


def baselines(items: list[dict]) -> dict:
    flip = random.Random(SEED)
    return {"oracle": accuracy(items, lambda i: i["label"] == "faulty"),
            "coin_flip": accuracy(items, lambda i: flip.random() < 0.5),
            "diff_size": best_threshold(items, lambda i: prlib.changed_lines(i["content"]["diff"])),
            "touches_tests": best_threshold(items, lambda i: int(prlib.touches_tests(i["content"]["diff"]))),
            "description_length": best_threshold(items, lambda i: len(i["content"]["description"]))}


def summary(items: list[dict]) -> str:
    from collections import Counter
    lines = [f"{len(items)} items: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(
        f"{i['source']}/{i['fault_type'] or 'clean'}" for i in items).items()))]
    lines.append("base snapshots: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(
        i["content"]["repo"].split("/")[1].split("-")[0] for i in items).items())))
    for label in ("clean", "faulty"):
        sizes = [i["evidence"]["changed_lines"] for i in items if i["label"] == label]
        lines.append(f"changed lines, {label}: mean {statistics.mean(sizes):.1f}, median {statistics.median(sizes)}, "
                     f"min {min(sizes)}, max {max(sizes)}; touches tests {sum(i['evidence']['touches_tests'] for i in items if i['label'] == label)}")
    lines.append("baselines: " + ", ".join(f"{k} {v:.3f}" for k, v in baselines(items).items()))
    return "\n".join(lines)


# ------------------------------------------------------------------ snapshots from git (history, and this repo's modules)
def git_show(commit: str, path: str) -> str:
    return subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, check=True, capture_output=True,
                          text=True).stdout


def cut(text: str, start: str, end: str | None) -> str:
    lines = text.splitlines(keepends=True)
    a = next(i for i, line in enumerate(lines) if line.startswith(start))
    b = next(i for i, line in enumerate(lines) if i > a and line.startswith(end)) if end else len(lines)
    return "".join(lines[:a] + lines[b:]).rstrip("\n") + "\n"


def snapshot() -> None:
    """Re-create repos/hist-* (pre-fix files, and the carved bases) and repos/judgetools from git."""
    import shutil
    history = _load("eval_targets_spec_actual", HERE / "spec_actual.py").HISTORY
    for name, h in history.items():
        files = {p: git_show(h["commit"], p) for p in h["paths"]}
        for path, start, end in h.get("cut", []):
            files[path] = cut(files[path], start, end)
        files = prlib.apply_ops(files, h.get("ops", []))
        shutil.rmtree(REPOS / name, ignore_errors=True)
        prlib.write_repo(files, REPOS / name)
    files = {p: git_show(JUDGETOOLS["commit"], p) for p in JUDGETOOLS["paths"]}
    for path, text in prlib.read_repo(REPOS / "judgetools").items() if (REPOS / "judgetools").exists() else []:
        if path.startswith("tests/") or path == "README.md":  # the snapshot's own tests and note are kept
            files[path] = text
    prlib.write_repo(files, REPOS / "judgetools")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--snapshot", action="store_true", help="re-create the history snapshots from git first")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args(argv)
    if args.snapshot:
        snapshot()
    items = build(workers=args.workers)
    errs = common.validate("pr", items)
    if errs:
        raise SystemExit("validate():\n  " + "\n  ".join(errs))
    common.save("pr", items)
    print(summary(items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
