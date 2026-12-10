# Contributing

Corrections are welcome, above all a claim that does not hold for your judge or your task.

## Set up

```bash
git clone https://github.com/phungmanhcuong/llm-as-judge-research
cd llm-as-judge-research
pip install pytest coverage
```

## Check your change

CI runs the same commands:

```bash
python3 tools/gen_docs.py --check
coverage run -m pytest -q
```

Two more checks run inside the tests and can be run alone:

| Command | What it checks |
|---|---|
| `python3 tools/evidence.py` | every number in an evidence table, every verdict word and every hand-typed number against the result files |
| `python3 tools/plant_check.py` | each check fails on a planted mistake |

## Rules for changes

- Every number needs a source: a paper (arXiv id with the table or page) or a file in this repository.
- To report a claim that does not hold, open an issue with the row id (for example A6 or B15), the judge model and
  version, the number of items, what you measured and how to reproduce it.
- Changes reach `main` only through a pull request that passes the `sonar / sonar` check and the tests.

## Docs

Pages that carry the generated-file header are built by `tools/gen_docs.py`; edit their sources instead
(`facts.json`, `stats.json`, `reports/2026-12-deep-research/findings.md`, `results/`), then run
`python3 tools/gen_docs.py`. The test fails when a generated page is out of date.

| When you add | Do this |
|---|---|
| a number to a table | give the table an `Evidence` column that names the file and field ([format](docs/evidence.md)) |
| a number to hand-written text | register the phrase and its source in `docs/data/traced.json`, or mark it `unverified` there with the reason |
| a diagram with a number | generate it in `tools/doc_blocks.py`; a hand-drawn diagram may not show numbers |
