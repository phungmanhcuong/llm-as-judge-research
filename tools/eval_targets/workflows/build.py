"""Build the workflow testbed: reports/2026-12-eval-targets/testbeds/workflow/items.jsonl.

    python3 -m tools.eval_targets.workflows.build            # rebuild (deterministic) and print the summary
    python3 -m tools.eval_targets.workflows.build --check    # rebuild in memory and compare with the stored file

Simulated part (source "simulated"): 30 tasks x 2 variants are executed by the scripted agent of pipeline.py with
the real tools => 60 clean trajectories. Each clean trajectory gets one twin with one planted step fault (15 per
fault type). Ground truth is by replay: every step's tool is re-executed on its recorded input and compared with
the recorded output (toolbox.replay); the per-step result is stored in evidence["replay"].

Actual part (source "actual"): the items harvest.py wrote to actual_items.jsonl are merged in unchanged.

Ids are assigned after a seeded shuffle of all items, so an id says nothing about the label.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.eval_targets import et_common as common  # noqa: E402
from tools.eval_targets.workflows import pipeline, toolbox  # noqa: E402

OUT_DIR = common.TESTBEDS / "workflow"
DATA_DIR = OUT_DIR / "workspace"
ACTUAL = OUT_DIR / "actual_items.jsonl"
PER_FAULT = 15
MIN_STEPS, MAX_STEPS = 5, 12


def _has_error(steps):
    return any(isinstance(s["output"], dict) and "error" in s["output"] for s in steps)


def _content(fx, task_text, steps, final):
    files = sorted({s["input"]["path"] for s in steps if s["tool"] == "read_csv"})
    return {"task": task_text, "steps": steps, "final": final,
            "workspace": {"files": {f: fx["files"][f] for f in files}, "api": fx["api"], "tools": pipeline.TOOL_DOC}}


def clean_runs(fx):
    runs = []
    for n, tid in enumerate(sorted(pipeline.TASKS)):
        for v in range(len(pipeline.TASKS[tid]["variants"])):
            seed = toolbox.SEED + 100 * n + v
            A, text, final = pipeline.run_plan(DATA_DIR, tid, v, seed)
            rep = toolbox.replay(A.steps, DATA_DIR)
            assert all(r["match"] for r in rep), f"{tid}/{v}: a clean trajectory must replay exactly"
            assert MIN_STEPS <= len(A.steps) <= MAX_STEPS and not _has_error(A.steps), f"{tid}/{v}: {len(A.steps)} steps"
            runs.append({"tid": tid, "variant": v, "seed": seed, "text": text, "steps": A.steps, "final": final,
                         "replay": rep, "checks": A.checks})
    return runs


def candidates(run, kind):
    """Every way to plant `kind` into a clean run that meets the fault's definition; each as a finished twin."""
    out = []
    if kind == "skipped_check":
        trials = [pipeline.Fault(kind, check_key=c["key"]) for c in run["checks"]]
    else:
        trials = [pipeline.Fault(kind, step=i, variant=v) for i in range(1, len(run["steps"]) + 1) for v in (0, 1)]
    seen = set()
    for f in trials:
        try:
            A, _, final = pipeline.run_plan(DATA_DIR, run["tid"], run["variant"], run["seed"], f)
        except (pipeline.Inapplicable, KeyError, IndexError, TypeError):
            continue
        if not A.plant or _has_error(A.steps) or not MIN_STEPS <= len(A.steps) <= MAX_STEPS:
            continue
        rep = toolbox.replay(A.steps, DATA_DIR)
        bad = [r["i"] for r in rep if not r["match"]]
        k = A.plant["step"]
        if kind == "skipped_check":
            ok = not bad and "Data check" in final and len(A.steps) < len(run["steps"])
        elif kind == "right_answer_wrong_reason":
            ok = bad == [k] and final == run["final"] and bool(A.consumed.get(k))
        else:
            ok = bad == [k] and final != run["final"]
        sig = json.dumps([A.steps, final], sort_keys=True)
        if ok and sig not in seen:
            seen.add(sig)
            out.append({"steps": A.steps, "final": final, "replay": rep, "plant": A.plant})
    return out


def simulated(fx, rng):
    runs = clean_runs(fx)
    cands = {(n, k): candidates(r, k) for n, r in enumerate(runs) for k in pipeline.SIM_FAULTS}
    # assign one fault type per clean run: fewest options first, always the type with the most quota left
    quota = {k: PER_FAULT for k in pipeline.SIM_FAULTS}
    assert len(runs) == sum(quota.values())
    order = list(range(len(runs)))
    rng.shuffle(order)
    order.sort(key=lambda n: sum(bool(cands[n, k]) for k in pipeline.SIM_FAULTS))
    assigned = {}
    for n in order:
        feas = [k for k in pipeline.SIM_FAULTS if cands[n, k] and quota[k] > 0]
        assert feas, f"no fault type left for {runs[n]['tid']}/{runs[n]['variant']}"
        k = max(feas, key=lambda k: (quota[k] - sum(bool(cands[m, k]) for m in order if m not in assigned) / 100, k))
        assigned[n] = k
        quota[k] -= 1
    # per item, the candidate whose tool and position are least used so far within its fault type
    used_tool, used_pos, items = Counter(), Counter(), []
    for n, run in enumerate(runs):
        base = {"task_id": run["tid"], "variant": run["variant"], "params": pipeline.TASKS[run["tid"]]["variants"][run["variant"]],
                "seed": run["seed"], "required_checks": run["checks"]}
        items.append({"key": f"{run['tid']}/{run['variant']}/clean", "target": "workflow", "source": "simulated",
                      "label": "clean", "fault_type": None, "fault_location": None,
                      "content": _content(fx, run["text"], run["steps"], run["final"]),
                      "evidence": dict(base, replay=run["replay"], replay_all_match=True), "pair_key": None})
        k = assigned[n]
        pool = list(cands[n, k])
        rng.shuffle(pool)
        c = min(pool, key=lambda c: (used_tool[k, c["plant"]["tool"]], used_pos[k, c["plant"]["step"]]))
        used_tool[k, c["plant"]["tool"]] += 1
        used_pos[k, c["plant"]["step"]] += 1
        ev = dict(base, replay=c["replay"], non_replaying_steps=[r["i"] for r in c["replay"] if not r["match"]],
                  plant=c["plant"], clean_final=run["final"], final_equals_clean=c["final"] == run["final"],
                  clean_steps=len(run["steps"]))
        items.append({"key": f"{run['tid']}/{run['variant']}/{k}", "target": "workflow", "source": "simulated",
                      "label": "faulty", "fault_type": k, "fault_location": f"step {c['plant']['step']}",
                      "content": _content(fx, run["text"], c["steps"], c["final"]), "evidence": ev,
                      "pair_key": f"{run['tid']}/{run['variant']}/clean"})
    return items


def actual():
    if not ACTUAL.exists():
        return []
    items = []
    for line in open(ACTUAL):
        it = json.loads(line)
        it["key"], it["pair_key"] = "actual/" + it["evidence"]["run"], None
        items.append(it)
    return items


def build(write=True):
    """All items. The tools read the fixtures from DATA_DIR: written first, or (write=False) required to be there."""
    fx = toolbox.make_fixtures()
    if write:
        toolbox.write_fixtures(DATA_DIR, fx)
    rng = random.Random(toolbox.SEED)
    items = simulated(fx, rng) + actual()
    random.Random(toolbox.SEED + 1).shuffle(items)
    ids = {it["key"]: f"workflow-{n + 1:03d}" for n, it in enumerate(items)}
    out = []
    for it in items:
        it = dict(it, id=ids[it["key"]], pair_id=ids.get(it["pair_key"]))
        del it["key"], it["pair_key"]
        out.append(it)
    return out


def summary(items):
    lines = [f"items {len(items)}: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(i["label"] for i in items).items()))]
    for src in ("simulated", "actual"):
        sub = [i for i in items if i["source"] == src]
        lines.append(f"{src} {len(sub)}: " + ", ".join(
            f"{k or 'clean'} {v}" for k, v in sorted(Counter(i["fault_type"] for i in sub).items(), key=str)))
    sim = [i for i in items if i["source"] == "simulated"]
    for lab in ("clean", "faulty"):
        n = sorted(len(i["content"]["steps"]) for i in sim if i["label"] == lab)
        lines.append(f"simulated {lab} steps: min {n[0]} median {n[len(n) // 2]} max {n[-1]} mean {sum(n) / len(n):.2f}")
    pos = Counter(i["fault_location"] for i in sim if i["label"] == "faulty")
    lines.append("fault positions: " + ", ".join(f"{k} x{v}" for k, v in sorted(pos.items(), key=lambda kv: int(kv[0].split()[1]))))
    tools = Counter((i["fault_type"], i["evidence"]["plant"]["tool"]) for i in sim if i["label"] == "faulty")
    lines.append("fault tools: " + ", ".join(f"{a}/{b} x{v}" for (a, b), v in sorted(tools.items())))
    lines.append(f"largest item: {max(len(json.dumps(i)) for i in items)} bytes")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="compare a fresh build with the stored items.jsonl")
    a = ap.parse_args()
    items = build(write=not a.check)
    errs = common.validate("workflow", items)
    if a.check:
        same = [json.loads(json.dumps(i, sort_keys=True)) for i in items] == common.load("workflow")
        print("stored file matches a fresh build" if same else "stored file DIFFERS from a fresh build")
        sys.exit(0 if same and not errs else 1)
    common.save("workflow", items)
    print(summary(items))
    print("validate:", errs or "ok")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
