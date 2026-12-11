"""Harvest ACTUAL agent trajectories (real runs with a real outcome check) into the workflow item format.

    python3 -m tools.eval_targets.workflows.harvest --scan     # what exists: runs, PASS/FAIL counts per source
    python3 -m tools.eval_targets.workflows.harvest            # select, convert, write actual_items.jsonl
    python3 -m tools.eval_targets.workflows.build              # then rebuild items.jsonl

Two run layouts are understood (both are Claude Code CLI stream-json transcripts):

    ladder   <root>/logs/rNN.session.jsonl + <root>/rNN/score.json ("passed") + <root>/rNN/home/prompt.txt
             e.g. /mnt/data/<user>/swe-muse/20261210-muse-ember-high. New ladder runs: --ladder <root> (repeatable).
    lab      <root>/runs2/INDEX2.tsv + <run>/events-1.jsonl + <run>/score.json ("solved": hidden fail-to-pass and
             pass-to-pass tests) + <run>/prompt-1.txt, e.g. /mnt/data/cc-playbook-lab/phase2.

label: PASS = clean, FAIL = faulty / actual_fail. fault_location is "outcome": the scorers report which hidden tests
failed, not which step caused it. The score and the scorer output go to `evidence` only, never to `content`.
Host paths of a run are replaced by short neutral ones (/ws, /run) and the host's user name by "agent".

Default selection (deterministic; 15 PASS + 15 FAIL):
    --pairs 10        lab tasks solved in one baseline run and not in another: one PASS + one FAIL run of the SAME
                      task and setup, the two with the closest number of steps
    --extra-fail 5    one FAIL run each of further such lab tasks
    --ladder-pass 5   ladder PASS runs (the ones with the fewest steps), --ladder-fail 0 ladder FAIL runs
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.eval_targets import et_common as common  # noqa: E402

OUT = common.TESTBEDS / "workflow" / "actual_items.jsonl"
LADDER_GLOB = "/mnt/data/*/swe-muse/20261210-muse-ember-high"   # default ladder run(s), wherever the user folder is
LAB_ROOT = "/mnt/data/cc-playbook-lab/phase2"
LAB_SETUP = "B0"                 # the baseline arm: the request only, no playbook
LAB_STAGES = ("confirm", "screen")
BUDGET = 36000                   # bytes of json.dumps(content); the item limit is 40 KB
MIN_STEPS, MAX_STEPS = 3, 30
SCORE_KEEP = 2000                # characters of any one score.json value kept in evidence


# ---------------------------------------------------------------- transcript -> steps

def _text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") if isinstance(b, dict) and b.get("type") == "text" else
                         (f"[{b.get('type')}]" if isinstance(b, dict) else str(b)) for b in content)
    return "" if content is None else str(content)


def parse_transcript(path):
    """(steps, final) from a stream-json transcript: one step per top-level tool call, in order, untruncated.
    The agent's text before a call is the step's `action`; subagent-internal events are left out."""
    steps, by_id, pending, last_text, result = [], {}, [], "", None
    for line in open(path, errors="replace"):
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("parent_tool_use_id"):
            continue
        if e.get("type") == "result":
            result = e.get("result") if isinstance(e.get("result"), str) else result
            continue
        if e.get("type") not in ("assistant", "user"):
            continue
        content = (e.get("message") or {}).get("content")
        if isinstance(content, str):
            continue
        for b in content or []:
            if not isinstance(b, dict):
                continue
            if e["type"] == "assistant" and b.get("type") == "text" and b.get("text", "").strip():
                pending.append(b["text"].strip())
                last_text = b["text"].strip()
            elif e["type"] == "assistant" and b.get("type") == "tool_use":
                s = {"i": len(steps) + 1, "action": "\n".join(pending), "tool": b.get("name", ""),
                     "input": b.get("input") or {}, "output": ""}
                pending = []
                steps.append(s)
                by_id[b.get("id")] = s
            elif e["type"] == "user" and b.get("type") == "tool_result" and b.get("tool_use_id") in by_id:
                by_id[b["tool_use_id"]]["output"] = _text(b.get("content"))
    return steps, (result or last_text or "")


def _cut(s, n, tail=0.5):
    """At most about n characters of s: the head and the tail, with the number of characters left out between."""
    if len(s) <= n:
        return s
    t = int(n * tail)
    h = n - t
    return s[:h] + f"\n...[{len(s) - h - t} characters left out]...\n" + (s[-t:] if t else "")


def _cut_input(x, n):
    if isinstance(x, str):
        return _cut(x, n)
    if isinstance(x, list):
        return [_cut_input(v, n) for v in x]
    if isinstance(x, dict):
        return {k: _cut_input(v, n) for k, v in x.items()}
    return x


def fit(task, steps, final, budget=BUDGET):
    """content that fits the budget: step inputs (commands, edits) are kept longer than outputs, file reads are
    cut hardest, command outputs keep more of their tail (where test results are). None if it cannot fit."""
    lim_in, lim_out = 6000, 3000
    while True:
        out = []
        for s in steps:
            lo = lim_out // 2 if s["tool"] in ("Read", "Grep", "Glob") else lim_out
            out.append({"i": s["i"], "action": _cut(s["action"], max(300, lim_in // 4)), "tool": s["tool"],
                        "input": _cut_input(s["input"], lim_in),
                        "output": _cut(s["output"], lo, tail=0.65 if s["tool"] == "Bash" else 0.3)})
        content = {"task": _cut(task, 9000, tail=0.2), "steps": out, "final": _cut(final, 5000)}
        if len(json.dumps(content)) <= budget:
            return content, {"input_chars": lim_in, "output_chars": lim_out}
        if lim_out <= 120:
            return None, None
        lim_in, lim_out = int(lim_in * 0.8), int(lim_out * 0.8)


def scrub(obj, subs):
    """Apply path replacements to every string of a JSON value."""
    if isinstance(obj, str):
        for a, b in subs:
            obj = obj.replace(a, b)
        return obj
    if isinstance(obj, list):
        return [scrub(v, subs) for v in obj]
    if isinstance(obj, dict):
        return {k: scrub(v, subs) for k, v in obj.items()}
    return obj


# ---------------------------------------------------------------- run layouts

def _users(path):
    """Host user names that must not reach an item: the current user and the owner of the run folder."""
    names = {Path.home().name, os.environ.get("USER") or ""}
    try:
        names.add(Path(path).owner())
    except (KeyError, OSError):
        pass
    return sorted(n for n in names if n and n != "root")


def _score_for_evidence(score):
    return {k: (v if len(json.dumps(v)) <= SCORE_KEEP else json.dumps(v)[:SCORE_KEEP] + "...") for k, v in score.items()}


def ladder_runs(root):
    root = Path(root)
    for sc in sorted(root.glob("r[0-9][0-9]/score.json")):
        rung = sc.parent.name
        tr = root / "logs" / f"{rung}.session.jsonl"
        if not tr.exists():
            continue
        score = json.loads(sc.read_text())
        if "passed" not in score:
            continue
        prompt = (sc.parent / "home" / "prompt.txt")
        task = prompt.read_text() if prompt.exists() else ""
        tm = sorted((sc.parent / "ws").glob(f"{rung}-*/TASK.md"))
        if tm:
            task += f"\n\n--- {tm[0].parent.name}/TASK.md ---\n" + tm[0].read_text()
        dashed = str(root).replace("/", "-")
        subs = [(f"{root}/{rung}/ws", "/ws"), (f"{root}/{rung}/home", "/home/agent"), (str(root), "/run"),
                (dashed, "-run"), (str(root.parent), "/opt/ladder")] + [(u, "agent") for u in _users(root)]
        yield {"kind": "ladder", "run": f"{root.name}/{rung}", "path": str(root / rung), "transcript": str(tr),
               "task": task, "passed": bool(score["passed"]), "score": score, "subs": subs, "task_id": rung,
               "setup": root.name, "check": "ladder scorer for the rung (hidden tests or answer key), score.json"}


def lab_runs(root, setup=LAB_SETUP, stages=LAB_STAGES):
    root = Path(root)
    idx = root / "runs2" / "INDEX2.tsv"
    if not idx.exists():
        return
    for r in csv.DictReader(open(idx), delimiter="\t"):
        if r["status"] != "ok" or r["stage"] not in stages or (setup and r["setup"] != setup):
            continue
        d = root / r["run"]
        if not (d / "events-1.jsonl").exists() or not (d / "score.json").exists() or (d / "events-2.jsonl").exists():
            continue
        score = json.loads((d / "score.json").read_text())
        if score.get("status") != "ok" or "solved" not in score:
            continue
        yield {"kind": "lab", "run": r["run"], "path": str(d), "transcript": str(d / "events-1.jsonl"),
               "task": (d / "prompt-1.txt").read_text(), "passed": bool(score["solved"]), "score": score,
               "subs": [(u, "agent") for u in _users(d)],
               "task_id": r["task"], "setup": r["setup"], "repo": r["repo"],
               "check": "hidden tests in a container: fail-to-pass (f2p) and pass-to-pass (p2p), score.json"}


def convert(run):
    """The run as an item (without id), or None with a reason when it cannot be used."""
    steps, final = parse_transcript(run["transcript"])
    if not MIN_STEPS <= len(steps) <= MAX_STEPS:
        return None, f"{len(steps)} steps"
    if not final.strip():
        return None, "no final message"
    content, cut = fit(run["task"], steps, final)
    if content is None:
        return None, "does not fit the size budget"
    content = scrub(content, run["subs"])
    m = common.LEAK_RE.search(json.dumps(content))
    if m:
        return None, f"content has a word the leak rule rejects ({m.group(0)})"
    path = run["path"]
    for u in _users(path):
        path = path.replace(f"/{u}/", "/<user>/")
    ev = {"run": run["run"], "layout": run["kind"], "source_path": path, "task_id": run["task_id"],
          "setup": run["setup"], "check": run["check"], "verdict": "PASS" if run["passed"] else "FAIL",
          "score": scrub(_score_for_evidence(run["score"]), run["subs"]), "steps": len(steps), "kept_chars": cut}
    return {"target": "workflow", "source": "actual", "label": "clean" if run["passed"] else "faulty",
            "fault_type": None if run["passed"] else "actual_fail",
            "fault_location": None if run["passed"] else "outcome", "content": content, "evidence": ev,
            "pair_id": None}, ""


# ---------------------------------------------------------------- selection

def _round_robin(groups):
    """Interleave lists (in sorted key order) so that the head of the result is spread over the groups."""
    keys, out, n = sorted(groups), [], 0
    while any(groups[k] for k in keys):
        k = keys[n % len(keys)]
        if groups[k]:
            out.append(groups[k].pop(0))
        n += 1
    return out


def select(ladder_roots, lab_root, pairs, extra_fail, ladder_pass, ladder_fail, log=print):
    chosen = []
    # ladder: the runs with the fewest steps (they lose the least to truncation)
    lad = []
    for root in ladder_roots:
        for run in ladder_runs(root):
            it, why = convert(run)
            if it:
                lad.append(it)
            else:
                log(f"  skipped {run['run']}: {why}")
    lad.sort(key=lambda it: (it["evidence"]["steps"], it["evidence"]["run"]))
    chosen += [it for it in lad if it["label"] == "clean"][:ladder_pass]
    chosen += [it for it in lad if it["label"] == "faulty"][:ladder_fail]
    # lab: tasks with both outcomes in the baseline arm
    by_task = defaultdict(list)
    for run in lab_runs(lab_root) if lab_root else []:
        by_task[run["task_id"]].append(run)
    mixed = defaultdict(list)
    for tid in sorted(by_task):
        runs = by_task[tid]
        if len({r["passed"] for r in runs}) < 2:
            continue
        conv = [it for it, _ in (convert(r) for r in sorted(runs, key=lambda r: r["run"])) if it]
        ok = [it for it in conv if it["label"] == "clean"]
        bad = [it for it in conv if it["label"] == "faulty"]
        if ok and bad:
            p, f = min(((p, f) for p in ok for f in bad), key=lambda pf: (
                abs(pf[0]["evidence"]["steps"] - pf[1]["evidence"]["steps"]), pf[0]["evidence"]["run"], pf[1]["evidence"]["run"]))
            mixed[runs[0]["repo"]].append((p, f))
    order = _round_robin(mixed)
    for p, f in order[:pairs]:
        p["evidence"]["paired_run"], f["evidence"]["paired_run"] = f["evidence"]["run"], p["evidence"]["run"]
        chosen += [p, f]
    extra = [f for _, f in order[pairs:pairs + extra_fail]]
    if len(extra) < extra_fail and lab_root:
        # not enough baseline tasks with both outcomes: FAIL runs (baseline first, then the other arms) of further
        # tasks that some run of any arm did solve
        used = {it["evidence"]["task_id"] for pf in order for it in pf}
        every = defaultdict(list)
        for run in lab_runs(lab_root, setup=None):
            every[run["task_id"]].append(run)
        more = defaultdict(list)
        for tid in sorted(every):
            runs = every[tid]
            if tid in used or len({r["passed"] for r in runs}) < 2:
                continue
            for r in sorted(runs, key=lambda r: (r["setup"] != LAB_SETUP, r["setup"], r["run"])):
                it = None if r["passed"] else convert(r)[0]
                if it:
                    more[r["repo"]].append(it)
                    break
        extra += _round_robin(more)[:extra_fail - len(extra)]
    if len(order) < pairs or len(extra) < extra_fail:
        log(f"  found {min(len(order), pairs)} of {pairs} pairs and {len(extra)} of {extra_fail} extra FAIL runs")
    return chosen + extra


def scan(ladder_roots, lab_root):
    for root in ladder_roots:
        runs = list(ladder_runs(root))
        c = Counter("PASS" if r["passed"] else "FAIL" for r in runs)
        print(f"ladder {root}: {len(runs)} runs with transcript and score: PASS {c['PASS']}, FAIL {c['FAIL']}")
        for r in runs:
            steps, _ = parse_transcript(r["transcript"])
            print(f"  {r['run']}  {'PASS' if r['passed'] else 'FAIL'}  {len(steps)} steps  {r['transcript']}")
    if lab_root:
        for setup in (LAB_SETUP, None):
            runs = list(lab_runs(lab_root, setup=setup))
            c = Counter("PASS" if r["passed"] else "FAIL" for r in runs)
            tasks = defaultdict(set)
            for r in runs:
                tasks[r["task_id"]].add(r["passed"])
            print(f"lab {lab_root} (stages {'+'.join(LAB_STAGES)}, setup {setup or 'any'}): {len(runs)} scored runs: "
                  f"PASS {c['PASS']}, FAIL {c['FAIL']}; {len(tasks)} tasks, "
                  f"{sum(len(v) == 2 for v in tasks.values())} with both outcomes")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--ladder", action="append", help="ladder run root (repeatable); default: the Muse Ember run")
    ap.add_argument("--lab", default=LAB_ROOT, help="playbook-lab phase2 root; '' to leave it out")
    ap.add_argument("--pairs", type=int, default=10)
    ap.add_argument("--extra-fail", type=int, default=5)
    ap.add_argument("--ladder-pass", type=int, default=5)
    ap.add_argument("--ladder-fail", type=int, default=0)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    roots = a.ladder or sorted(glob.glob(LADDER_GLOB))
    if a.scan:
        scan(roots, a.lab)
        return
    items = select(roots, a.lab, a.pairs, a.extra_fail, a.ladder_pass, a.ladder_fail)
    items.sort(key=lambda it: it["evidence"]["run"])
    with open(a.out, "w") as f:
        for it in items:
            f.write(json.dumps(it, sort_keys=True) + "\n")
    c = Counter((it["evidence"]["layout"], it["evidence"]["verdict"]) for it in items)
    print(f"wrote {len(items)} items to {a.out}: " + ", ".join(f"{k[0]} {k[1]} {v}" for k, v in sorted(c.items())))
    for it in items:
        e = it["evidence"]
        print(f"  {e['verdict']}  {e['steps']:>2} steps  {len(json.dumps(it['content'])):>6} bytes  {e['run']}")


if __name__ == "__main__":
    main()
