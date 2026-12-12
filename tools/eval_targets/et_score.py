"""Score judge-team runs on the eval-target testbeds.

    python3 tools/eval_targets/et_score.py RUN_DIR [RUN_DIR ...] [--json out.json]

Per run: accuracy (no verdict = wrong), faulty recall (planted/actual defects caught), clean specificity (clean items
passed), balanced accuracy, location hit rate (faulty items called faulty AND located: the judge's location names the
same sentence id / step number / file and line within 3), no-verdict rate, calls per item; 95% CIs by Wilson for
rates and percentile bootstrap (2000 draws, seed 0) for balanced accuracy; recall per fault type.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from collections import defaultdict
from pathlib import Path


def wilson(k: int, n: int) -> list[float] | None:
    if n == 0:
        return None
    p, z = k / n, 1.96
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def rate(k: int, n: int) -> dict:
    return dict(k=k, n=n, rate=round(k / n, 4) if n else None, ci95=wilson(k, n))


def located(gold: str | None, got: str | None) -> bool:
    """Same sentence id (s3), same step (step 4) or same file with line within 3. Only the FIRST location the judge
    names counts, so listing many locations earns nothing (red-team note from Muse round 4)."""
    if not gold or not got:
        return False
    g, h = gold.strip().lower(), got.strip().lower()
    for pat in (r"\bs(\d+)\b", r"step\s*(\d+)"):
        mg, mh = re.search(pat, g), re.search(pat, h)
        if mg:
            return bool(mh) and mg.group(1) == mh.group(1)
    mg = re.match(r"(.+?):(\d+)", g)
    if mg:
        path, line = mg.group(1).split("/")[-1], int(mg.group(2))
        first = re.search(r"([\w./-]+):(\d+)", h)
        return bool(first) and first.group(1).split("/")[-1] == path and abs(int(first.group(2)) - line) <= 3
    return g == h


def score_rows(rows: list[dict]) -> dict:
    faulty = [r for r in rows if r["label"] == "faulty"]
    clean = [r for r in rows if r["label"] == "clean"]
    tp = sum(r["verdict"] == "faulty" for r in faulty)
    tn = sum(r["verdict"] == "clean" for r in clean)
    rng = random.Random(0)
    bals = []
    for _ in range(2000):
        f = rng.choices(faulty, k=len(faulty)) if faulty else []
        c = rng.choices(clean, k=len(clean)) if clean else []
        if f and c:
            bals.append((sum(r["verdict"] == "faulty" for r in f) / len(f) + sum(r["verdict"] == "clean" for r in c) / len(c)) / 2)
    bals.sort()
    by_type = defaultdict(list)
    for r in faulty:
        by_type[r["fault_type"]].append(r["verdict"] == "faulty")
    return dict(
        items=len(rows), accuracy=rate(tp + tn, len(rows)), faulty_recall=rate(tp, len(faulty)),
        clean_specificity=rate(tn, len(clean)),
        balanced_accuracy=dict(value=round((tp / len(faulty) + tn / len(clean)) / 2, 4) if faulty and clean else None,
                               ci95=[round(bals[49], 4), round(bals[1949], 4)] if bals else None),
        location_hit=rate(sum(r["verdict"] == "faulty" and located(r["fault_location"], r.get("location")) for r in faulty),
                          len(faulty)),
        no_verdict=rate(sum(r["verdict"] is None for r in rows), len(rows)),
        calls_per_item=round(sum(r.get("calls", 0) for r in rows) / len(rows), 2) if rows else None,
        recall_by_type={t: rate(sum(v), len(v)) for t, v in sorted(by_type.items())},
        by_source={s: rate(sum((r["verdict"] == r["label"]) for r in rows if r["source"] == s),
                           sum(r["source"] == s for r in rows)) for s in ("actual", "simulated")})


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("runs", nargs="+", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    out = {}
    for d in a.runs:
        meta = json.loads((d / "run.json").read_text())
        rows = [json.loads(line) for line in open(d / "results.jsonl")]
        out[d.name] = dict(meta, **score_rows(rows))
        s = out[d.name]
        pct = lambda x: "-" if x is None else f"{100 * x:.1f}%"  # noqa: E731
        print(f"{d.name:28s} n={s['items']:3d} bal.acc {pct(s['balanced_accuracy']['value'])} "
              f"recall {pct(s['faulty_recall']['rate'])} spec {pct(s['clean_specificity']['rate'])} "
              f"loc {pct(s['location_hit']['rate'])} no-verdict {pct(s['no_verdict']['rate'])} calls/item {s['calls_per_item']}")
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
