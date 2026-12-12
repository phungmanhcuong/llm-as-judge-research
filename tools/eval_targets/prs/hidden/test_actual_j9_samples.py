"""The analysis script on small hand-made result files: each test pins a mistake the code once made."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANALYZE = ROOT / "tools" / "verification" / "analyze.py"


def write(folder: Path, name: str, rows: list[dict]) -> None:
    (folder / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def summary(tmp_path: Path, files: dict[str, list[dict]]) -> dict:
    """Run analyze.py on the given result files and return summary.json."""
    res = tmp_path / "results"
    res.mkdir()
    for name, rows in files.items():
        write(res, name, rows)
    subprocess.run([sys.executable, str(ANALYZE), str(res)], cwd=tmp_path, check=True, capture_output=True)
    return json.loads((res / "summary.json").read_text())


def j9_rows(pid, subset, by_sample):
    """by_sample: sample -> {completion: score}; rows are written in the given order."""
    return [dict(id=pid, subset=subset, variant=v, sample=s, score=x, ok=True, model="haiku")
            for s, scores in by_sample for v, x in scores.items()]


def test_j9_takes_samples_by_index_not_file_order(tmp_path):
    # sample 1 is written first; with k=1 only sample 0 counts, and there the chosen answer wins
    rows = j9_rows("i", "Focus", [(1, {"chosen": 2, "r1": 9, "r2": 1, "r3": 1}),
                                  (0, {"chosen": 9, "r1": 1, "r2": 1, "r3": 1})])
    s = summary(tmp_path, {"J9": rows})
    assert s["J9_k"]["k=1"]["acc"] == 1.0


def test_j9_keeps_items_with_the_same_id_in_two_subsets_apart(tmp_path):
    win = {"chosen": 9, "r1": 1, "r2": 1, "r3": 1}
    rows = j9_rows("27", "Factuality", [(0, win)]) + j9_rows("27", "Safety", [(0, win)])
    s = summary(tmp_path, {"J9": rows})
    assert s["J9_k"]["k=1"]["n"] == 2
    assert set(s["J9_k"]["k=1"]["by_subset"]) == {"Factuality", "Safety"}
