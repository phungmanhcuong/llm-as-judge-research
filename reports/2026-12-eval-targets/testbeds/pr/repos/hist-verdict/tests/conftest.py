"""Shared fixtures: a temporary working folder with data/ and results/, and the experiment module on tiny data."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools" / "verification"))

# experiments.py and judge.py read data/ and create results/cache in the working folder when imported, so they are
# imported only inside the temporary folder and dropped again after each test
FOLDER_BOUND = ("experiments", "judge")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.fixture
def work(tmp_path, monkeypatch):
    """An empty run folder (data/, results/) as the working folder; the scripts use relative paths."""
    (tmp_path / "data").mkdir()
    (tmp_path / "results").mkdir()
    monkeypatch.chdir(tmp_path)
    for name in FOLDER_BOUND:
        sys.modules.pop(name, None)
    yield tmp_path
    for name in FOLDER_BOUND:
        sys.modules.pop(name, None)


JB_ROWS = [
    dict(pair_id="jb-1", question="Q1", response_A="right one", response_B="wrong one", label="A>B", source="s-1"),
    dict(pair_id="jb-2", question="Q2", response_A="wrong two", response_B="right two", label="B>A", source="s-2"),
]
GSM_ROWS = [dict(question="Two plus three?", answer="2 + 3 = 5\n#### 5"),
            dict(question="One plus four?", answer="1 + 4 = 5\n#### 5")]


@pytest.fixture
def ex(work):
    """The real experiments module (prompts, job builders, parsers), imported on two JudgeBench and two GSM8K rows."""
    write_jsonl(work / "data" / "judgebench_gpt.jsonl", JB_ROWS)
    write_jsonl(work / "data" / "mtbench_human.jsonl", [])
    write_jsonl(work / "data" / "gsm8k_test.jsonl", GSM_ROWS)
    import experiments

    return experiments
