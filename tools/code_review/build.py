"""Build the code-review test sets from the golden code_review items, labelled only by hidden tests.

Two sets:
  verify   the 100 pointwise golden items as they are: a task statement and a whole program, gold PASS or FAIL
           from the ladder's hidden tests (golden/code_review.jsonl).
  changes  for each PASS program, two changes of the same shape: a neutral change (2 behaviour-keeping edits plus,
           when one is safe, a rename) and a bug change (the same edits plus one edit that breaks it). Both changed
           programs are run on the hidden tests by the repository's own scorer functions
           (tools/golden/code_review.py rerun_cf / rerun_lc): the neutral program must pass, the bug program must
           fail, else the next candidate plan is tried. The base program is run again too.

Runs on the machine that holds the model ladder, inside a sandbox (it executes model-written code):

    python3 tools/code_review/build.py sandbox --ladder <ladder root> --work <dir>   # one systemd unit, needs sudo
    python3 tools/code_review/build.py run --ladder <ladder root> --work <dir>       # what the unit runs
"""

from __future__ import annotations

import argparse
import difflib
import getpass
import json
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "golden"))
sys.path.insert(0, str(HERE))
import code_review as cr  # noqa: E402
import edits as ed  # noqa: E402

GOLDEN = cr.ROOT / "golden" / "code_review.jsonl"
RERUN = cr.ROOT / "golden" / "code_review_rerun.jsonl"
SEED = 20261210
TRIES = 6  # candidate plans tried per program
SLOW_BASE = 150  # seconds: a program whose own scorer run takes longer is left out (logged)
BUDGET = 120  # seconds for one scorer run of a changed program, at least; else 3 x the base program's own run
LIMIT = {"budget": 14400}  # the base program runs with the scorer's own timeout


def capped_nice(cmd, **kw):
    """cr.nice with the scorer's own timeout lowered to BUDGET: a changed program that loops is not run to 8 x the
    limit on every test."""
    kw["timeout"] = min(kw.get("timeout") or LIMIT["budget"], LIMIT["budget"])
    return ORIGINAL_NICE(cmd, **kw)


ORIGINAL_NICE = cr.nice
cr.nice = capped_nice


def items() -> list[dict]:
    log = {r["item"]: r for r in map(json.loads, open(RERUN)) if r.get("item")}
    out = []
    for r in map(json.loads, open(GOLDEN)):
        if r["format"] != "pointwise":
            continue
        lad, pid = log[r["id"]]["problem"].split("|")
        out.append(dict(r, ladder=lad, pid=pid, program=log[r["id"]]["program"]))
    return out


def label(pools: cr.Pools, it: dict, code: str) -> tuple[str | None, dict]:
    """PASS / FAIL / None (no definite label) from the hidden tests."""
    r = dict(ladder=it["ladder"], pid=it["pid"], detail="changed program", sol="")
    with tempfile.TemporaryDirectory(prefix="crv-") as tmp:
        try:
            if it["ladder"] == "hard-old":   # scored by the old ladder's bench; the prompt tag is the rung
                res = cr.rerun_bench(pools.ladder, dict(r, rung=int(it["prompt_ref"]["tag"])), code, Path(tmp))
            elif it["ladder"] == "leetcode":
                res = cr.rerun_lc(pools, r, code, Path(tmp))
            else:
                res = cr.rerun_cf(pools, r, code, it["language"], Path(tmp))
        except subprocess.TimeoutExpired:
            # over the budget (3 x the base program's whole scorer run, at least BUDGET seconds)
            res = dict(label=("FAIL", "over the time budget"))
    lab = res.get("label")
    return (lab[0] if lab else None), {k: v for k, v in res.items() if k in ("AC", "WA", "RE", "TLE", "n_tests",
                                                                           "passed", "total", "label", "v", "ev")}


def udiff(a: str, b: str, name: str) -> str:
    return "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), f"a/{name}", f"b/{name}", n=3))


def run(a: argparse.Namespace) -> int:
    pools = cr.Pools(a.ladder)
    work = a.work
    out_path = work / "changes.jsonl"
    done = {json.loads(l)["base_item"] for l in open(out_path)} if out_path.exists() else set()
    verify = []
    if a.source:   # more base programs: the PASS items of a verify.jsonl (bigset), less those already in the golden set
        golden = {it["answer"] for it in items()}
        source = [dict(v, answer=v["program"]) for v in map(json.loads, open(a.source))
                  if v["program"] not in golden and v["ladder"] != "hard-old"]
    for it in (source if a.source else items()):
        task = it["task"] if a.source else cr.task_text(a.ladder, it["ladder"], it["prompt_ref"]["tag"])
        verify.append(dict(id=it["id"], gold=it["gold"], language=it["language"], ladder=it["ladder"], pid=it["pid"],
                           task=task, program=it["answer"]))
        if it["gold"] != "PASS" or it["id"] in done:
            continue
        t0 = time.time()
        code, lang = it["answer"], it["language"]
        name = "sol.py" if lang == "python3" else "sol.cpp"
        LIMIT["budget"] = 14400
        tb = time.time()
        base_label, base_facts = label(pools, it, code)
        LIMIT["budget"] = max(BUDGET, int(3 * (time.time() - tb)))
        rec = dict(base_item=it["id"], language=lang, ladder=it["ladder"], pid=it["pid"], base_label=base_label,
                   budget_s=LIMIT["budget"],
                   base_facts=base_facts, tries=[])
        rng = random.Random(f"{SEED}-{it['id']}")
        renames = ed.rename_candidates(code, lang)
        new_name = None
        if renames:
            old = rng.choice(renames)
            new_name = (old, old + "_val" if len(old) > 2 else old + "_v")
        rec["base_seconds"] = round(time.time() - tb, 1)
        if rec["base_seconds"] > SLOW_BASE:
            rec["skipped"] = f"the base program's scorer run took over {SLOW_BASE} s"
        elif base_label == "PASS":
            for neutral, bug in ed.plan_pair(code, lang, rng)[:TRIES]:
                n_code = ed.apply(code, neutral)
                b_code = ed.apply(code, neutral + [bug])
                if new_name:
                    n_code, b_code = ed.rename(n_code, *new_name), ed.rename(b_code, *new_name)
                n_lab, n_facts = label(pools, it, n_code)
                b_lab, b_facts = (label(pools, it, b_code) if n_lab == "PASS" else (None, {}))
                rec["tries"].append(dict(neutral=[e["kind"] for e in neutral], bug=bug["kind"], neutral_label=n_lab,
                                         bug_label=b_lab))
                if n_lab == "PASS" and b_lab == "FAIL":
                    old_line = code.split("\n")[bug["line"] - 1]
                    rec.update(ok=True, base=code, neutral=n_code, buggy=b_code,
                               neutral_diff=udiff(code, n_code, name), buggy_diff=udiff(code, b_code, name),
                               bug=dict(line=bug["line"], kind=bug["kind"], old=old_line,
                                        new=b_code.split("\n")[bug["line"] - 1]),
                               neutral_edits=[dict(line=e["line"], kind=e["kind"]) for e in neutral],
                               rename=list(new_name) if new_name else None, neutral_facts=n_facts, bug_facts=b_facts)
                    break
        rec.setdefault("ok", False)
        rec["seconds"] = round(time.time() - t0, 1)
        with open(out_path, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(it["id"], rec["ok"], len(rec["tries"]), rec["seconds"], flush=True)
    with open(work / "verify.jsonl", "w") as f:
        for v in verify:
            f.write(json.dumps(v) + "\n")
    print("verify items:", len(verify), flush=True)
    return 0


def verify2(a: argparse.Namespace) -> int:
    """The larger verify set: every ladder program with a definite stored FAIL label, and for each one PASS program
    (of the same problem when one exists, else of the same ladder), comments removed as for the golden items. Each
    program is run again on the hidden tests here; it is kept only if this run gives the stored label. The golden
    items are included as they are (already run twice)."""
    import sanitize
    pools = cr.Pools(a.ladder)
    out_path = a.work / "verify2_log.jsonl"
    done = {json.loads(l)["sol"] for l in open(out_path)} if out_path.exists() else set()
    rows = [r for r in cr.inventory(a.ladder, None) if r.get("stored") and r["ladder"] in Pools_LADDERS]
    golden_up = {r["upstream_id"] for r in map(json.loads, open(GOLDEN))}
    by_problem: dict = {}
    for r in rows:
        r["language"] = "python3" if r["sol"].endswith(".py") else "cpp17"
        raw = Path(r["sol"]).read_text(errors="replace")
        r["code"], _ = sanitize.clean(raw, r["language"])
        r["upstream_id"] = f"{r['ladder']}/{r['pid']}/{cr.sha(raw)[:12]}"
        by_problem.setdefault((r["ladder"], r["pid"]), []).append(r)
    rng = random.Random(SEED)
    chosen, seen = [], set()
    fails = [r for r in rows if r["stored"][0] == "FAIL"]
    rng.shuffle(fails)
    for f in fails:
        if cr.sha(f["code"]) in seen:
            continue
        seen.add(cr.sha(f["code"]))
        chosen.append(f)
        same = [p for p in by_problem[(f["ladder"], f["pid"])] if p["stored"][0] == "PASS" and cr.sha(p["code"]) not in seen]
        pool = same or [p for p in rows if p["ladder"] == f["ladder"] and p["stored"][0] == "PASS"
                        and cr.sha(p["code"]) not in seen]
        if pool:
            p = rng.choice(pool)
            seen.add(cr.sha(p["code"]))
            chosen.append(p)
    print("chosen", len(chosen), flush=True)
    for r in chosen:
        if r["sol"] in done:
            continue
        it = dict(ladder=r["ladder"], pid=r["pid"], language=r["language"])
        LIMIT["budget"] = 600
        t0 = time.time()
        lab, facts = label(pools, it, r["code"])
        rec = dict(sol=r["sol"], ladder=r["ladder"], pid=r["pid"], tag=r["tag"], language=r["language"],
                   setting=r["setting"], stored=r["stored"][0], rerun=lab, facts=facts, golden=r["upstream_id"] in golden_up,
                   code=r["code"], seconds=round(time.time() - t0, 1))
        with open(out_path, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(r["sol"], r["stored"][0], lab, rec["seconds"], flush=True)
    return 0


def bigset(a: argparse.Namespace) -> int:
    """work/big/verify.jsonl from verify2_log.jsonl: only programs whose rerun gave the stored label."""
    out_dir = a.work.parent / "big"
    out_dir.mkdir(exist_ok=True)
    n = 0
    with open(out_dir / "verify.jsonl", "w") as out:
        for r in map(json.loads, open(a.work / "verify2_log.jsonl")):
            if r["rerun"] is None or r["rerun"] != r["stored"]:
                continue
            out.write(json.dumps(dict(id=f"v2-{r['ladder']}-{r['pid']}-{cr.sha(r['code'])[:10]}", gold=r["stored"],
                                      language=r["language"], ladder=r["ladder"], pid=r["pid"],
                                      task=cr.task_text(a.ladder, r["ladder"], r["tag"]), program=r["code"],
                                      golden=r.get("golden"), source=r["sol"])) + "\n")
            n += 1
    (out_dir / "changes.jsonl").touch()
    print(n, "items")
    return 0


Pools_LADDERS = ("easy", "hard-new", "leetcode")


def sandbox(a: argparse.Namespace) -> int:
    sys.path.insert(0, str(HERE.parent / "golden"))
    import rerun_log as rl
    props = [*[p for p in rl.SANDBOX if not p.startswith("RuntimeMaxSec")], "RuntimeMaxSec=21600",
             f"User={getpass.getuser()}", f"BindPaths={a.work.resolve()}",
             *[f"BindReadOnlyPaths={p}" for p in (cr.ROOT, a.ladder.resolve())]]
    cmd = ["sudo", "-n", "systemd-run", "--wait", "--collect", "--pipe", f"--unit={a.unit}",
           "--setenv=PATH=/usr/bin:/bin", "--setenv=HOME=/tmp", "--setenv=PYTHONDONTWRITEBYTECODE=1",
           *[f"--property={p}" for p in props], a.python, "-I", str(Path(__file__).resolve()), a.inner,
           "--ladder", str(a.ladder.resolve()), "--work", str(a.work.resolve()),
           *(["--source", str(a.source.resolve())] if a.source else [])]
    return subprocess.run(cmd).returncode


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("stage", choices=["run", "verify2", "sandbox", "bigset"])
    ap.add_argument("--inner", default="run", choices=["run", "verify2"], help="sandbox: the stage the unit runs")
    ap.add_argument("--ladder", required=True, type=Path)
    ap.add_argument("--work", required=True, type=Path)
    ap.add_argument("--python", default="/usr/bin/python3.11")
    ap.add_argument("--unit", default="crv-build")
    ap.add_argument("--source", type=Path, help="run: base programs from this verify.jsonl instead of the golden set")
    a = ap.parse_args(argv)
    a.work.mkdir(parents=True, exist_ok=True)
    return {"run": run, "verify2": verify2, "sandbox": sandbox, "bigset": bigset}[a.stage](a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
