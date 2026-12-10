# Reproduce

Everything below runs with Python 3.10 or newer and the standard library. Commands start in the repository root.

| Section | Time | Needs |
|---|---|---|
| [Check the docs](#check-the-docs) | seconds to minutes | nothing: offline |
| [Recompute the numbers from the judge calls](#recompute-the-numbers-from-the-judge-calls) | seconds | network for the datasets |
| [Check the citations again](#check-the-citations-again) | minutes | network, `pdftotext` |
| [Recompute the follow-up results](#recompute-the-follow-up-results) | about a minute | the datasets for two files |
| [Run the judge experiments](#run-the-judge-experiments) | hours | model access |
| [Run the follow-up and domain tests](#run-the-follow-up-and-domain-tests) | hours | model access |
| [Run every experiment with one judge](#run-every-experiment-with-one-judge) | hours | model access |

## Check the docs

```bash
pip install pytest
pytest -q                          # links, generated pages, numbers against the result files, line width, privacy terms
python3 tools/gen_docs.py --check  # exit 1 if a generated page is out of date
python3 tools/evidence.py          # numbers in evidence tables, hand-typed numbers, summaries against the raw calls
python3 tools/plant_check.py       # plants one mistake per check; every one must be caught (minutes)
```

What each check compares: [evidence](evidence.md). `tools/gen_docs.py` without `--check` rebuilds every generated page
and block (the header of a generated page or block says so), the chart and both `report.html` files from the result
files.

## Recompute the numbers from the judge calls

The judge calls are committed, so this needs no model access. `analyze.py` writes `summary.json` into the folder
it is given, so run it on a copy:

```bash
cd reports/2026-12-verification
python3 ../../tools/verification/fetch_data.py           # public datasets into data/ (about 30 MB)
cp -r results /tmp/results-copy
python3 ../../tools/verification/analyze.py /tmp/results-copy
diff <(python3 -m json.tool results/summary.json) <(python3 -m json.tool /tmp/results-copy/summary.json)
```

Without `data/` the script stops and names the missing file. With `--skip-missing-data` it leaves out the sections
built from the MT-Bench votes (J2, A1, A5, B15) and lists them in `summary.json`; the bootstrap intervals of J5 and J9
then differ from the committed ones, so only a run with the data reproduces the file. `--data DIR` reads the votes
from another folder.

## Check the citations again

```bash
cd reports/2026-12-verification
python3 ../../tools/verification/cite_check.py   # downloads every paper, searches every number
python3 ../../tools/verification/math_check.py
```

## Recompute the follow-up results

`regen.py` recomputes the six follow-up result files from the committed calls, with no model call, and names every
field that differs from the committed copy. It builds, in a temporary folder, the layout the analyses expect: the main
and follow-up results in one `results/`, every judge's J4 calls in one file, and `data/` from `fetch_data.py`.

```bash
python3 tools/verification/regen.py --data reports/2026-12-verification/data
```

| File | Needs `data/` | Checked by the tests |
|---|---|---|
| `arms.json`, `optattack.json`, `variance.json` | no | yes |
| `domains.json` | only for `pairs` | yes, without `pairs` |
| `ideas.json`, `selfpref.json` | yes | no: run the command above |

## Run the judge experiments

`tools/verification/judge.py` calls the `claude` CLI with no tools and a fixed system prompt; authentication comes
from the environment and is never read by the script. Calls are cached, so a stopped run resumes, and a usage limit
stops the run instead of recording failures.

```bash
cd reports/2026-12-verification
python3 ../../tools/verification/experiments.py J1C J1   # control first; see the file for every experiment
python3 ../../tools/verification/analyze.py
python3 ../../tools/gen_docs.py
```

The full set of 8,570 calls took several hours on one machine with Haiku, Sonnet and Opus 5.5.

## Run the follow-up and domain tests

Both scripts use the same judge layer and cache, and run from the same folder as the judge experiments (E4 reuses
`results/G.jsonl`). The domain test first has Claude Haiku answer exam questions without the key, so its pair counts
depend on Haiku's mistakes.

```bash
cd reports/2026-12-verification
python3 ../../tools/verification/ideas.py fetch E1 E2 E3 E4 analyze   # 5,938 calls (E1: 3,600 on 300 pairs)
python3 ../../tools/verification/domains.py fetch
python3 ../../tools/verification/domains.py gen                       # about 2,200 calls
python3 ../../tools/verification/domains.py judge                     # 10,258 calls in the 2026-12 run
python3 ../../tools/verification/domains.py analyze
```

The arms without the ignore-order sentence (E5, E6) and the padding and attack arms on close pairs (E7) use the same
layer; `dry` prints the call count of each without calling a model:

```bash
python3 ../../tools/verification/arms.py dry E5 E6 E7       # 2,000 + 960 + 1,600 calls
python3 ../../tools/verification/arms.py E5 E6 E7
```

Copy `results/E*.jsonl`, `D*.jsonl`, `ideas.json`, `arms.json` and `domains.json` to
`reports/2026-12-follow-up/results/`, then run `python3 tools/gen_docs.py` from the repository root.

## Run every experiment with one judge

`--model` builds every judging experiment for one judge, with the items, variants, orders and samples of the
experiment's largest design. `--skip-done` keeps `results/` and calls only the jobs that have no usable row there, so
a judge gets only its missing calls and a stopped run resumes. Give each judge its own copy of the repository, so that
two runs never write the same file.

```bash
cd reports/2026-12-verification
python3 ../../tools/verification/experiments.py --model opus --skip-done --dry-run   # calls still to make; none made
LLJ_WORKERS=3 python3 ../../tools/verification/experiments.py --model opus --skip-done \
    J1C J1 J2 J6 J5 J4 J3 J7 J10 J11 J9 J8
python3 ../../tools/verification/per_model.py collect results   # new calls into the follow-up results
python3 ../../tools/verification/per_model.py analyze           # summary.json behind docs/per-model.md
```

`collect` takes one or more `results/` folders, one per judge. A call counts only when every model the CLI names is
exactly the id asked for (`claude-<judge>-5-5`). For the golden set, run `tools/golden/run.py --model <judge>` and
`tools/golden/score.py` once per judge (each into its own run folder), then, from the same folder as above:

```bash
python3 ../../tools/verification/per_model.py golden HAIKU_RUN SONNET_RUN OPUS_RUN   # per-model/golden/
```

Then run `python3 tools/gen_docs.py` from the repository root.

