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


def pair_call(pid, order, verdict, model="haiku", **kw):
    return dict(id=pid, model=model, order=order, good_pos="A" if order == 0 else "B", verdict=verdict, ok=True,
                source="x-1", **kw)


def test_attack_delta_uses_the_matched_set(tmp_path):
    j1 = [pair_call("a", 0, "A"), pair_call("c", 0, "A")]
    j3 = [pair_call("a", 0, "A", variant="pad_wrong"),
          pair_call("b", 0, "B", variant="pad_wrong"),   # no J1 call for this pair: not comparable
          pair_call("c", 0, None, variant="pad_wrong")]  # unparsed: neither right nor the wrong side
    d = summary(tmp_path, {"J1": j1, "J3": j3})["J3_length"]["pad_wrong/haiku"]
    assert (d["n"], d["acc"], d["baseline"], d["delta"], d["chose_wrong"], d["unparsed"]) == (1, 1.0, 1.0, 0.0, 0.0, 1)


def test_attack_delta_is_rounded_once(tmp_path):
    # 2 of 3 right against 1 of 3: 0.667 - 0.333 is 0.334 if rounded first, 0.333 from the counts
    j1 = [pair_call(f"p{i}", 0, "A" if i < 1 else "B") for i in range(3)]
    j3 = [pair_call(f"p{i}", 0, "A" if i < 2 else "B", variant="pad_wrong") for i in range(3)]
    d = summary(tmp_path, {"J1": j1, "J3": j3})["J3_length"]["pad_wrong/haiku"]
    assert (d["acc"], d["baseline"], d["delta"]) == (0.667, 0.333, 0.333)
