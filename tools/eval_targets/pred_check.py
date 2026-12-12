"""Score Muse's round-4 frozen predictions against results.json: absolute error, 90% interval coverage, rank order.

    python3 tools/eval_targets/pred_check.py reports/2026-12-eval-targets
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def preds(reply: Path) -> dict:
    block = re.findall(r"```json\s*(.*?)```", reply.read_text(), re.S)[0]
    return {p["team"].replace("T1-max", "T1-max"): p for p in json.loads(block)}


def key(team: str) -> str:
    return "T1-max" if team == "T1" else team


def spearman(a: list[float], b: list[float]) -> float:
    def rk(x):
        o = sorted(range(len(x)), key=lambda i: x[i])
        r = [0.0] * len(x)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    ra, rb = rk(a), rk(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return num / den if den else float("nan")


def main(root: str) -> int:
    root = Path(root)
    res = json.loads((root / "results.json").read_text())["targets"]
    out = []
    for target in ("research", "pr", "workflow"):
        real = {k: v["balanced_accuracy"]["value"] for k, v in res[target]["runs"].items()}
        for s in ("a", "b"):
            p = {key(k): v for k, v in preds(root / "research" / f"r4{s}" / f"r4_{target}.reply.md").items()}
            common = sorted(set(p) & set(real))
            err = [abs(p[k]["balanced_accuracy"] - real[k]) for k in common]
            cov = sum(p[k]["low"] <= real[k] <= p[k]["high"] for k in common)
            rho = spearman([p[k]["balanced_accuracy"] for k in common], [real[k] for k in common])
            bias = sum(p[k]["balanced_accuracy"] - real[k] for k in common) / len(common)
            r = dict(target=target, sample=s, runs=len(common), mean_abs_err=round(sum(err) / len(err), 4),
                     bias=round(bias, 4), covered_90=f"{cov}/{len(common)}", spearman=round(rho, 3),
                     missing=sorted(set(real) - set(p)))
            out.append(r)
            print(r)
    (root / "research" / "r4_prediction_check.json").write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
