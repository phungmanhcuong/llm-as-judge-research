"""Results of the code review study: compact per-call files and summary.json (stdlib only).

    python3 tools/code_review/summarize.py --runs <host runs dir> --out reports/2026-12-code-review/results

Reads the run files named in RUNS, keeps per call only what the numbers need (id, kind, split, group, gold,
verdict, correct, model, mode, method, seconds, error), writes results/<run>.jsonl, and computes summary.json:
metrics per run (score.metrics) and the paired comparisons in COMPARE (score.compare). Items listed in
excluded.json are left out (score.rows), with the count per reason in summary.json#label_audit.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score  # noqa: E402

MODELS = ("haiku", "sonnet", "opus")
KEEP = ("id", "kind", "split", "group", "gold", "verdict", "line", "bug_line", "correct", "located", "model", "mode",
        "method", "seconds", "error")

# run name in results -> source run file stem (per model)
RUNS = {
    # verify, dev (golden dev + larger set dev, labels audited)
    "dev_v1_single": "d1-v1-{m}-single", "dev_v1_agent": "d1-v1-{m}-agent",
    "dev_v2_single": "r2-v2-{m}-single", "dev_v3_agent": "r2-v3-{m}-agent",
    "dev_v4_single": "r3-v4-{m}-single", "dev_v5_single": "r4-v5-{m}-single", "dev_v6_single": "r5-v6-{m}-single",
    # verify, held-out (run once, after the loop stopped)
    "heldout_v1_single": "h-v1-{m}-single", "heldout_v5_single": "h-v5-{m}-single",
    "heldout_v1_agent": "h-v1-{m}-agent",
    # synthetic one-mutation changes (dev) and the diff-only control
    "change_v1_single": "c1-v1-{m}-single", "change_v1_agent": "c1-v1-{m}-agent",
    "change_c0_diff_only": "c1-c0-{m}-single",
    # Stage B: real SWE-bench Verified changes
    "real_v1_single": "b-v1-{m}-single", "real_v5_single": "b-v5-{m}-single", "real_v1_agent": "b-v1-{m}-agent",
}
# (name, base run, new run, kind, key, split or None)
COMPARE = [
    ("dev_agent_vs_single_v1", "dev_v1_single", "dev_v1_agent", "verify", "correct", None),
    ("dev_v3_vs_v1_agent", "dev_v1_agent", "dev_v3_agent", "verify", "correct", None),
    ("dev_v2_vs_v1_single", "dev_v1_single", "dev_v2_single", "verify", "correct", None),
    ("dev_v4_vs_v1_single", "dev_v1_single", "dev_v4_single", "verify", "correct", None),
    ("dev_v5_vs_v4_single", "dev_v4_single", "dev_v5_single", "verify", "correct", None),
    ("dev_v5_vs_v1_single", "dev_v1_single", "dev_v5_single", "verify", "correct", None),
    ("dev_v6_vs_v5_single", "dev_v5_single", "dev_v6_single", "verify", "correct", None),
    ("heldout_v5_vs_v1_single", "heldout_v1_single", "heldout_v5_single", "verify", "correct", None),
    ("heldout_agent_vs_single_v1", "heldout_v1_single", "heldout_v1_agent", "verify", "correct", None),
    ("real_v5_vs_v1_single", "real_v1_single", "real_v5_single", "pr", "correct", None),
    ("real_agent_vs_single_v1", "real_v1_single", "real_v1_agent", "pr", "correct", None),
]


def compact(path: Path) -> list[dict]:
    return [{k: r.get(k) for k in KEEP} for r in score.rows(str(path))]


def by_split(rs: list[dict], split: str | None) -> list[dict]:
    return [r for r in rs if split is None or r.get("split") == split]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--runs", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    data: dict[str, dict[str, list[dict]]] = {}
    for name, stem in RUNS.items():
        for m in MODELS:
            src = a.runs / (stem.format(m=m) + ".jsonl")
            if not src.exists():
                continue
            rs = compact(src)
            data.setdefault(name, {})[m] = rs
    for name, per in data.items():
        with open(a.out / f"{name}.jsonl", "w") as f:
            for m in MODELS:
                for r in per.get(m, []):
                    f.write(json.dumps(r) + "\n")
    summary: dict = {"runs": {}, "compare": {}}
    for name, per in data.items():
        summary["runs"][name] = {m: score.metrics(rs) for m, rs in per.items()}
        if name.startswith("real_"):
            for split in ("dev", "heldout"):
                summary["runs"][f"{name}_{split}"] = {m: score.metrics(by_split(rs, split)) for m, rs in per.items()}
            for m, rs in per.items():
                tasks_ok = {r["group"] for r in rs if r["id"].endswith("/modelok")}
                model_only = [r for r in rs if r["group"] in tasks_ok and r["id"].rsplit("/", 1)[1] in ("model", "modelok")]
                human_vs = [r for r in rs if r["group"] in tasks_ok and r["id"].rsplit("/", 1)[1] in ("model", "gold")]
                summary["runs"].setdefault(f"{name}_model_written_only", {})[m] = score.metrics(model_only)
                summary["runs"].setdefault(f"{name}_human_fix_vs_model_bug_same_tasks", {})[m] = score.metrics(human_vs)
    for cname, base, new, kind, key, split in COMPARE:
        if base in data and new in data:
            summary["compare"][cname] = {m: score.compare(by_split(data[base][m], split), by_split(data[new][m], split),
                                                          kind, key)
                                         for m in MODELS if m in data[base] and m in data[new]}
    groups = json.load(open(HERE / "excluded.json"))["groups"]
    summary["label_audit"] = {f"reason_{i + 1}": dict(ids=len(g["ids"]), reason=g["reason"]) for i, g in
                              enumerate(groups)}
    (a.out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print("runs:", len(data), "comparisons:", len(summary["compare"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
