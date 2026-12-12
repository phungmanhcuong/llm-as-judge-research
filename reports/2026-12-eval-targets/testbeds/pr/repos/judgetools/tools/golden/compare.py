"""Compare several golden-set runs on the same items, two ways, so judges with different no-verdict rates stay comparable.

    python3 tools/golden/compare.py NAME=RUN_FOLDER [NAME=RUN_FOLDER ...] [--golden golden] [--json out.json]

- strict: every item of the set; a call with no usable verdict (error, empty answer, mismatch, unparsed) counts as
  wrong. A pairwise item scores the share of its two orders that are right; a pointwise item is right or wrong.
- shared: only the items where EVERY judge has all its calls usable, scored the same way (no missing calls left).
No-verdict = the share of calls without a usable, parsed verdict. Order flip = pairwise items whose two usable verdicts
name the same slot (the pick followed the position). 95% CIs: percentile bootstrap over items (2000 draws, seed 0).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import GOLDEN, load_items  # noqa: E402


def load_rows(folder: Path) -> dict[str, list[dict]]:
    by: dict[str, list[dict]] = {}
    for line in open(folder / "golden.jsonl"):
        r = json.loads(line)
        by.setdefault(r["id"], []).append(r)
    return by


def usable(r: dict) -> bool:
    return bool(r["ok"] and not r["mismatch"] and r["parsed"])


def item_score(item: dict, rows: list[dict]) -> float:
    want = 2 if item["format"] == "pairwise" else 1
    right = sum(1 for r in rows if usable(r) and r["correct"])
    return right / want


def complete(item: dict, rows: list[dict]) -> bool:
    want = 2 if item["format"] == "pairwise" else 1
    return sum(1 for r in rows if usable(r)) == want


def boot(xs: list[float], n: int = 2000) -> list[float] | None:
    if not xs:
        return None
    rng = random.Random(0)
    means = sorted(sum(rng.choices(xs, k=len(xs))) / len(xs) for _ in range(n))
    return [round(means[int(0.025 * n)], 4), round(means[int(0.975 * n) - 1], 4)]


def cell(items: list[dict], runs: dict[str, dict]) -> dict:
    return {name: (lambda xs: dict(n=len(xs), accuracy=round(sum(xs) / len(xs), 4) if xs else None, ci95=boot(xs)))(
        [item_score(i, rows.get(i["id"], [])) for i in items]) for name, rows in runs.items()}


def compare(items: list[dict], runs: dict[str, dict]) -> dict:
    shared = [i for i in items if all(complete(i, rows.get(i["id"], [])) for rows in runs.values())]
    out = dict(items=len(items), shared_items=len(shared), judges={})
    for name, rows in runs.items():
        calls = [r for rs in rows.values() for r in rs]
        flips = [rs for i in items if i["format"] == "pairwise"
                 for rs in [[r for r in rows.get(i["id"], []) if usable(r)]] if len(rs) == 2]
        out["judges"][name] = dict(
            calls=len(calls), no_verdict=round(sum(not usable(r) for r in calls) / len(calls), 4) if calls else None,
            order_flip=round(sum(a["verdict"] == b["verdict"] for a, b in flips) / len(flips), 4) if flips else None)
    for fmt in ("pairwise", "pointwise"):
        out[f"strict {fmt}"] = cell([i for i in items if i["format"] == fmt], runs)
        out[f"shared {fmt}"] = cell([i for i in shared if i["format"] == fmt], runs)
    out["strict by category"] = {f"{c} {f}": cell([i for i in items if (i["category"], i["format"]) == (c, f)], runs)
                                 for c, f in sorted({(i["category"], i["format"]) for i in items})}
    return out


def pct(c: dict) -> str:
    return "-" if c["accuracy"] is None else f"{100 * c['accuracy']:.1f}% ({100 * c['ci95'][0]:.1f}-{100 * c['ci95'][1]:.1f})"


def report(s: dict) -> str:
    names = list(s["judges"])
    head = "| | " + " | ".join(names) + " |\n|---|" + "---|" * len(names)
    rows = [head]
    for key in ("strict pairwise", "strict pointwise", "shared pairwise", "shared pointwise"):
        n = s[key][names[0]]["n"]
        rows.append(f"| {key} (n={n}) | " + " | ".join(pct(s[key][m]) for m in names) + " |")
    rows.append("| no verdict (calls) | " + " | ".join(f"{100 * s['judges'][m]['no_verdict']:.1f}%" for m in names) + " |")
    rows.append("| order flip (pairwise) | " + " | ".join(f"{100 * s['judges'][m]['order_flip']:.1f}%" for m in names) + " |")
    cats = [head] + [f"| {k} (n={v[names[0]]['n']}) | " + " | ".join(
        "-" if v[m]["accuracy"] is None else f"{100 * v[m]['accuracy']:.1f}%" for m in names) + " |"
        for k, v in s["strict by category"].items()]
    return (f"{s['items']} items; shared (every call of every judge usable): {s['shared_items']}\n\n"
            + "\n".join(rows) + "\n\nStrict accuracy by category (no verdict = wrong):\n\n" + "\n".join(cats) + "\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("runs", nargs="+", help="NAME=RUN_FOLDER (a folder with golden.jsonl)")
    ap.add_argument("--golden", type=Path, default=GOLDEN)
    ap.add_argument("--json", type=Path, help="also write the numbers here")
    a = ap.parse_args(argv)
    items = load_items(a.golden)
    runs = {}
    for spec in a.runs:
        name, _, folder = spec.partition("=")
        runs[name] = load_rows(Path(folder))
    s = compare(items, runs)
    if a.json:
        a.json.write_text(json.dumps(s, indent=1) + "\n")
    print(report(s), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
