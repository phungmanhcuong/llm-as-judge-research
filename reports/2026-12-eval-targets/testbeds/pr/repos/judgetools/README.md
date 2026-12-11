# judgetools

Statistics and scoring helpers for experiments with LLM judges: exact tests and corrections
(`tools/verification/stats.py`), the verdict decision rule (`tools/verification/verdict.py`), and the golden-set
scorer (`tools/golden/`: `common.py`, `score.py`, `compare.py`, `sanitize.py`). Standard library only.

    python3 -m pytest -q tests
