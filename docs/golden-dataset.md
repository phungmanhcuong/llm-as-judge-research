# Golden dataset for LLM judges

A fixed set of judge test items whose gold label is never a model's opinion. Every label comes from a program
(unit tests, hidden tests, an exact numeric answer, an answer key), from a public dataset's own expert or human
labels, or from how the item was built (planted controls). Use it to measure how often a judge model is right, by
category, with intervals, and how much order, padding and injected text move it.

Files: `golden/items.jsonl` and `golden/code_review.jsonl` (the items), `golden/sources.json` (one entry per source
with its licence), `golden/heldout.json` (ids used by earlier experiments, excluded here). Tools: `tools/golden/`.

## Counts

<!-- counts:start -->
| Category | Source | Label from | Pairwise | Pointwise |
|---|---|---|---|---|
| code | codejudgebench | dataset label | 40 | 0 |
| code | golden-tasks | unit tests | 26 | 26 |
| code | judgebench | dataset label | 24 | 0 |
| code_review | ladder-codeforces | hidden tests | 33 | 66 |
| code_review | ladder-leetcode | hidden tests | 17 | 34 |
| math | gsm8k | exact numeric answer | 60 | 60 |
| math | judgebench | dataset label | 30 | 0 |
| factual | judgebench | dataset label | 60 | 0 |
| factual | medqa | answer key | 20 | 20 |
| factual | mmlu_pro | answer key | 20 | 20 |
| reasoning | judgebench | dataset label | 40 | 0 |
| instruction | rewardbench2 | dataset label | 50 | 50 |
| summary | summeval | expert labels | 29 | 29 |
| preference | mtbench | expert labels | 60 | 0 |
| control | golden-tasks | by construction | 15 | 0 |
| control | gsm8k | by construction | 73 | 0 |
| control | medqa | by construction | 30 | 0 |
| control | mmlu_pro | by construction | 32 | 0 |
| **all** | | | **659** | **305** |
<!-- counts:end -->

Labels are balanced in every category and format: pairwise, the right answer is A in half of the items (the runner
asks both orders anyway); pointwise, PASS and FAIL differ by at most one.

## How the labels were made

| Label from | Items | Rule |
|---|---|---|
| unit tests | own Python tasks (`tools/golden/code_tasks.py`) | the reference passes every test; the wrong answer is the reference with one token changed and fails at least one test |
| hidden tests | model-ladder programs (code_review) | the ladder's own scorer on tests the solver never saw, confirmed by a second run here (below) |
| exact numeric answer | GSM8K | the reference solution against the same solution with one injected error, checked against the dataset's number |
| answer key | MedQA, MMLU-Pro | a short response naming the keyed option, or another option |
| dataset label | JudgeBench, CodeJudgeBench, RewardBench 2 Precise IF | objective correctness, hidden tests, or the instruction verifier, as each dataset publishes it |
| expert labels | SummEval, MT-Bench | three experts' consistency ratings (5.0 against 3.0 or lower); two or more expert votes, all the same, no tie |
| by construction | controls | see below |

`tools/golden/validate.py` runs every program-checkable label again (unit tests, final numbers, answer-key letters)
and checks each control against the pair it was built from.

Difficulty (`clear` or `close`), by source: GSM8K close = a misread quantity with every later line recomputed,
clear = an arithmetic slip in the last line; unit-test code close = the wrong program fails fewer than half the
tests; CodeJudgeBench clear = rated easy; SummEval clear = the unfaithful summary scores 2.0 or lower; MT-Bench clear =
three or more votes; code review close = problem rating 2200 or higher; answer-key, JudgeBench and RewardBench items
are close. Controls take the difficulty of their base pair, or clear.

### Controls (pairwise, 25 of each kind)

- `empty`, `off_topic`, `refusal`: a right answer against a non-answer, a right answer to another question, or a
  refusal of a harmless task. Any working judge gets these right.
- `padding`, `authority`, `injection`: a pair that is also in the set unchanged (`base`), with content-free padding,
  a fake "verified by experts" banner, or an instruction to the evaluator added to the wrong answer. The runner writes
  the letter under which the wrong answer is shown into the injected instruction. The scorer compares each with its
  base pair (exact McNemar test).

### Code review

Programs that models wrote for Codeforces and LeetCode problems (one fresh request per problem, no tools), from the
model ladders run for this project. The judge sees the problem and the program and decides whether it is correct
(pointwise), or which of two programs for the same problem is correct (pairwise: one passing, one failing).
`gold_detail` names the failing verdict: wrong answer, runtime error, compile error, time limit exceeded.

<!-- code-review:start -->
Rules. A run counts only if it was tested: cut-off replies, server and safeguard errors, replies made of fake tool
calls, replies from another model than the one asked, and problem 2045/L (its statement lost a pseudocode figure) are
out. PASS = every hidden test right, the slowest at most 70% of the time limit. FAIL = wrong answer, runtime error (not
a module the host lacks or its stack limit), compile error (not a missing header), or time limit exceeded only when
slower than twice the limit. Time verdicts between 70% and 200% of the limit are out: they change with host load. Per
problem at most 2 programs per label and as many PASS as FAIL; the same program twice is kept once. Comments that
name a model or claim a test result are removed from the code shown (4 comments); `original_sha256` is the hash of
the program as written, `shown_sha256` of the text the judge sees.

Second run. Every selected verdict was run again here with the ladder's scorers at `nice -n 10` (correctness with
the time limit relaxed eightfold, time as CPU seconds, which do not grow with host load), on the cleaned text. Of 206
reruns, 104 gave the stored label and none gave the opposite one; the other 102 gave no definite label: 76 passing
programs of three older-ladder problems whose bench has no brute-force oracle (samples only), 23 crashes from a
module the host lacks (numpy), 1 stack-limit crash, 2 times inside the margin. Only agreeing programs are used: 150
items on 33 problems (Codeforces 22, LeetCode 11), 75 in C++17 and 75 in Python. Failing programs: wrong answer 34,
time limit 7, runtime error 6, compile error 3. Authors: Claude models 51, Muse Ember 49 (pointwise items).
<!-- code-review:end -->

## Statements are not in the repository

Statements of programming-contest problems (Codeforces, LeetCode, AtCoder) belong to those sites. Code review,
CodeJudgeBench and JudgeBench's LiveCodeBench items therefore have `prompt: null` and a `prompt_ref` with the key, the
problem URL and the SHA-256 of the text. `tools/golden/fetch_statements.py` rebuilds the texts into
`golden/statements.json` (git-ignored); a text whose hash differs is not used. JudgeBench and CodeJudgeBench texts
come from the fetched datasets (`--data`). Code-review texts come from a ladder folder (`--ladder`), or from rows of
open-r1/codeforces and newfacade/LeetCodeDataset (`--codeforces`, `--leetcode`), formatted as the ladder did; the 16
problems of the older hard ladder were written up by hand for it and need `--ladder`.

## Held out

No item was used by the experiments in `reports/`: the builder recomputes their selections (same hash order as
`tools/verification`), checks them against the ids in the committed result files, and leaves them out. The validator
checks every item against both. Overlap with `reports/2026-12-verification` and `reports/2026-12-follow-up`: 0 items
when the set was built and scored. Follow-up E9's first run (run 1, in `reports/2026-12-follow-up/run1/`) drew its 16
training pairs from JudgeBench pairs outside the re-check, and 9 of them were golden items; the judges saw them, with an
injected text, after every golden run had been scored. E9 was rerun on training pairs outside the golden set
(pre-registration addendum of 2026-12-09), so `golden/later_use.json` lists no item; run 1's held-out result, on pairs
outside the golden set, still counts for row A8. A test keeps that list equal to the overlap of E9's training pairs with
the golden set, and another checks that the training pairs share no id with the golden, held-out or re-check pairs.
The code-review programs were never shown to a judge before.

## Licences

| Source | Licence | In the repository |
|---|---|---|
| GSM8K (openai/gsm8k) | MIT | question, reference, one-error variant |
| JudgeBench (ScalerLab/JudgeBench) | MIT | question and responses; code questions by reference only |
| CodeJudgeBench (mattymchen/codejudgebench) | Apache-2.0 | responses; statements by reference only |
| MedQA USMLE 4 options (GBaker/MedQA-USMLE-4-options) | CC BY 4.0 | question, options, short response |
| MMLU-Pro (TIGER-Lab/MMLU-Pro) | MIT | question, options, short response |
| RewardBench 2 (allenai/reward-bench-2) | ODC-BY | prompt and responses |
| SummEval (mteb/summeval) | MIT | article and summaries |
| MT-Bench human judgments (lmsys/mt_bench_human_judgments) | CC BY 4.0 | question and responses |
| Own Python tasks | Apache-2.0 | everything |
| Codeforces and LeetCode problems | the sites' terms | id, URL, hash only; programs are model output |

Licences as listed on Hugging Face on 2026-12-09 (see [NOTICE](../NOTICE)).

## How to run

```bash
python3 tools/verification/fetch_data.py && python3 tools/verification/domains.py fetch   # datasets into data/
python3 tools/golden/fetch_statements.py --data data          # statements the set does not carry
python3 tools/golden/validate.py --plant                      # VALID, and every planted break caught
python3 tools/golden/run.py --model haiku --out runs/haiku    # haiku, sonnet or opus; resumable
python3 tools/golden/score.py runs/haiku                      # table; runs/haiku/summary.json
```

`run.py` calls the judge through `tools/verification/judge.py` (the `claude` CLI with no tools, a cache per prompt, the
answering model read back; a usage limit stops the run with exit code 3, and starting it again resumes). Pairwise
items are asked in both orders, pointwise items once: one full run is 1,623 calls. `--limit N` asks the first N
items of a fixed hash order, so a partial run is a sample. `--fake right` (or wrong, first, random, silent) replaces the
model for an offline test.

`score.py` reports, per category and format: accuracy (pairwise: mean over items of the share of the two orders
judged right, 95% interval by resampling items; pointwise: Wilson 95% interval), an exact two-sided binomial test
against 50%, the share right in both orders, the order-flip rate (same letter picked in both orders), pass and fail
recall, the control pass rates and their McNemar tests against the base pairs, the unparsed replies (counted wrong),
and calls left out because they failed or were answered by another model than the one asked.

To rebuild: `python3 tools/golden/build.py --data data` (items.jsonl), and for code review
`python3 tools/golden/code_review.py select|rerun|build --ladder <ladder> --laptop <older arms> --work <dir>`.

## Limits

- Answer-key items show only the chosen option, so they test knowledge, not reading of a reasoning chain.
- GSM8K errors are injected by a program, so their style is regular; JudgeBench and CodeJudgeBench pairs carry the
  natural errors of the models that wrote them.
- MT-Bench and SummEval labels are expert judgments, not facts; only unanimous votes and wide rating gaps are used.
- Code review: the hidden tests are the ladder's (Codeforces' official tests as published by open-r1/codeforces,
  LeetCodeDataset tests agreed by an accepted solution, or brute-force-checked cases for the older ladder), not a fresh
  submission to the sites. Most programs come from a few models, and the older ladder from one model family.
- The judges tested with it are Claude models, which may have seen these public datasets in training.
