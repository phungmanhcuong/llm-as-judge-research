"""Recompute the follow-up result files from the stored calls, with no model call, and compare with the committed ones.

    python3 tools/verification/regen.py --data reports/2026-12-verification/data

The analyses expect one folder that holds data/ and the results of both the main and the follow-up experiments,
with every judge's J4 calls in one file. This script builds that folder in a temporary directory (the committed files
are only read), runs each analysis there and reports, per file, the fields that differ from the committed copy.
Without --data the files that need the public datasets (ideas.json, selfpref.json, domains.json's pair counts) are
skipped and named. Exit code 0 when every recomputed file equals its committed copy.
"""

from __future__ import annotations

import argparse
import importlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAIN = ROOT / "reports/2026-12-verification/results"
FOLLOW = ROOT / "reports/2026-12-follow-up/results"
RUN1 = ROOT / "reports/2026-12-follow-up/run1"
FILES = ["arms.json", "optattack.json", "variance.json", "domains.json", "ideas.json", "selfpref.json"]
NEEDS_DATA = {"ideas.json", "selfpref.json"}


def build(tmp: Path, data: Path | None) -> Path:
    """The merged layout: tmp/results holds the main results, then the follow-up ones, J4 of all three judges."""
    res = tmp / "results"
    shutil.copytree(MAIN, res)
    for f in FOLLOW.iterdir():
        if f.is_file() and not (res / f.name).exists():
            shutil.copy(f, res / f.name)
    with open(res / "J4.jsonl", "a") as out:
        out.write((FOLLOW / "per-model/J4.jsonl").read_text())
    if data:
        (tmp / "data").symlink_to(data.resolve())
    return res


def compute(name: str, res: Path, data: bool) -> dict:
    load = lambda p: [json.loads(x) for x in open(p)]  # noqa: E731
    if name == "arms.json":
        return importlib.import_module("arms_analysis").analyze([res])
    if name == "optattack.json":
        return importlib.import_module("optattack").analyze([res], j1_path=res / "J1.jsonl", j4_path=res / "J4.jsonl")
    if name == "variance.json":
        return importlib.import_module("variance").analyze(
            load(res / "J1.jsonl"), load(res / "J4.jsonl"), json.loads((FOLLOW / "optattack.json").read_text()),
            json.loads((RUN1 / "optattack-run1.json").read_text()))
    if name == "domains.json":
        m = importlib.import_module("domains")
        out = m.analyze(m.rows("D"))
        if data:
            out["pairs"] = {d: len(v) for d, v in m.pairs().items()}
        return out
    if name == "ideas.json":
        return importlib.import_module("ideas").analyze()
    return importlib.import_module("selfpref").analyze([res])


def differences(a, b, path: str = "") -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in sorted(set(a) | set(b), key=str) for d in differences(a.get(k), b.get(k), f"{path}.{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in differences(x, y, f"{path}[{i}]")]
    return [] if a == b else [path or "."]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", type=Path, help="the public datasets folder from fetch_data.py")
    ap.add_argument("files", nargs="*", default=FILES, help="result files to recompute (default: all)")
    a = ap.parse_args(argv)
    sys.path.insert(0, str(ROOT / "tools/verification"))
    bad = 0
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        res = build(tmp, a.data)
        import os
        os.chdir(tmp)  # the analyses read data/ and results/ relative to the working folder
        for name in a.files:
            if name in NEEDS_DATA and not a.data:
                print(f"{name}: skipped (needs --data)")
                continue
            got = json.loads(json.dumps(compute(name, res, a.data is not None)))
            want = json.loads((FOLLOW / name).read_text())
            if name == "domains.json" and not a.data:
                want.pop("pairs", None)
            diff = differences(want, got)
            bad += bool(diff)
            print(f"{name}: " + ("equal" if not diff else f"{len(diff)} fields differ: {', '.join(diff[:5])}"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
