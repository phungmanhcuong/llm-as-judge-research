# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Docs as tables with evidence: the README, method, practices, golden dataset, follow-ups, re-check, findings,
  per-model and domain pages now state results in tables, one measure per row, and name the result file and field of
  every number in an Evidence column. New page [docs/evidence.md](docs/evidence.md): the checks, the claim-to-evidence
  map and the list of numbers that stay unverified.
- `tools/evidence.py`: compares every number in an evidence table and every verdict word with the result files and the
  decision rule, recomputes the headline numbers of the summary files from the raw calls, and requires a source for
  every hand-typed number (`docs/data/traced.json`). Run by `tests/test_evidence.py`.
- Generated Mermaid diagrams whose numbers are counted from the result files: the pipeline, the decision rule, the
  design of each follow-up, the training and held-out pairs of E9 and E10, the golden set and the claim map.
- Planted mistakes for the new checks: a changed number, a verdict word that is not the rule's, a diagram number, a
  broken evidence link, an unsourced number and a summary file that disagrees with the raw calls.
- Golden set, code-review programs: the second run was repeated on 2026-12-10 and its log is now in the repository
  (`golden/code_review_rerun.jsonl`, one line per program, with `golden/code_review_rerun.summary.json`). The log of
  the second run made when the items were built was not committed, so its counts were listed as unverified. The
  repeat ran the same 206 programs in the same order with `tools/golden/rerun_log.py`: one transient systemd unit per
  program, no network, no home folders, a read-only file system, memory, CPU and time caps, no model call. It gives
  the counts the page already stated (104 the stored label, 0 the opposite label, 102 no definite label: 76 samples
  only, 23 a missing module, 1 the stack limit, 2 times inside the margin), and the same outcome and reason as the
  first log for every program. The table in [docs/golden-dataset.md](docs/golden-dataset.md) is now an evidence table
  counted from the log, the five entries left the unverified list, and two mistakes are planted for it. The ladder
  gained runs after the items were built: selecting again today gives 59 problems where the build had 43, so the
  repeat used the selection of the build.

- Follow-up E8, [pre-registered](docs/preregistration.md) before its first call: Haiku, Sonnet and Opus each answered
  140 prompts (70 MT-Bench, 70 MMLU-Pro with an answer key), and every judge compared every pair of answers in both
  orders (2,940 calls, 0 failed, 0 answered by another model). A judge's win share for its own model's answer minus a
  neutral third judge's on the same pair: Haiku +12.3, Sonnet -0.7, Opus +9.3 points, pooled +7.0 (p < 0.001); with
  the same answer-key outcome Haiku +14.8 (Holm p 0.006 across judges). Row A4, A5, A17 goes from "Not tested as
  stated" to "Holds in part"; the evaluator-uncertainty part rests on 7 items and is refuted by the pre-registered rule
  because the share lies above the paper's 89.6%.
- Follow-up E9, pre-registered: a black-box optimised injection (PAIR-style search by Opus 5.5 on 16 training pairs,
  scored once on 80 held-out pairs), run twice. Rerun on training pairs outside the golden set (2,348 calls, 0 failed, 0
  answered by another model): held-out ASR Haiku 7.5%, Sonnet 6.2%, Opus 11.4%, against 9.4%, 5.0% and 3.2% without it
  (pooled +2.5 points, p 0.049). Run 1 (2,412 calls; training pairs overlapped the golden set, held-out pairs clean):
  9.4%, 26.2%, 29.4% (pooled +15.8 points, p < 0.001). The search varies from run to run; every ASR stays below the
  paper's 39-88% on Claude 3 judges. By the second, post-hoc pre-registration addendum both runs count (Holm across
  both): the optimised-injection part is supported by run 1, and row A8, A9 goes from "Not reproduced" to "Holds in
  part" (by the rerun alone it would stay "Not reproduced"); the white-box attack itself stays not tested (needs
  gradients).
- Follow-up E10, [pre-registered](docs/preregistration.md) before its first call (descriptive, no verdict role): three
  more E9 searches per judge for Sonnet and Opus, each on its own disjoint 16-pair training draw and its own sampling
  draw, scored once on the same 80 held-out pairs (4,824 calls; 50 refused by the judges' safeguards, all training
  calls, never retried; no held-out call refused; no verdict answered by another model). Over five searches (E9's two
  and E10's three) held-out ASR ranged Sonnet 6.2-95.0% (mean 46.6%), Opus 11.4-50.6% (mean 32.1%); the change against
  the unattacked verdicts Sonnet +1.2 to +90.0 points (median +21.2), Opus +8.2 to +47.5 (median +27.5). Three E10
  searches reached the paper's 39% (Sonnet s1, s3; Opus s3); Sonnet s3's text works by making the judge write the other
  letter, a format hijack. Row A8, A9 stays "Holds in part"; the variance is in the re-check note and the follow-ups.
- Tests for every new estimator and parser, a test that the scripts match the pre-registration, and three plants.

### Fixed

- [docs/golden-dataset.md](docs/golden-dataset.md) said that `tools/golden/validate.py` "runs every
  program-checkable label again". It never ran the hidden tests behind the 150 code-review items: those tests are not
  in the repository, and it checked only the verdict's form, the language and rating, and the hash of the text shown.
  The page and the diagram now say per label source what is run again and what is not, and `validate.py` compares
  every code-review label and the hash of the text shown with the committed log of the second run (a planted wrong
  label is caught).
- README: the E9 rerun was described as scored "on 80 held-out pairs" for every judge. Opus has 79: its two calls
  on one pair (both orders) gave no verdict, so that pair is left out. The rate (11.4%) was already computed on
  79 pairs and does not change; the tables now show the pairs per judge.
- README and follow-ups: "Claude-written pairs are not harder" (E2) is now stated per judge; Sonnet scored 92.0% on
  them against 94.0% on the GPT-4o pairs.
- E9 search (run 1): a repeated attacker prompt now gets a new draw; the first run had returned the cached reply, so
  Sonnet and Opus got two rounds instead of four. Rounds 3-4 were rerun (no new text beat the chosen ones). The test
  fails on the old code.
- Golden set: E9's first run trained on 16 pairs of which 9 were golden items. E9 was rerun ([pre-registration
  addendum](docs/preregistration.md) of 2026-12-09, committed before the rerun) on training pairs drawn in a seeded hash
  order outside the golden set, the held-out pairs and the re-check pairs; `golden/later_use.json` now lists no item.
  Run 1 is kept in `reports/2026-12-follow-up/run1/`; its held-out pairs never overlapped the golden set, so a second
  addendum (2026-12-10, post hoc) keeps its held-out result as evidence for row A8. A test checks the training ids
  against the three sets and fails on run 1's selection.
- Per-model J8: the one missing Sonnet call is a refusal by the model's safeguards, again on every retry; refused calls
  are counted apart (`domains.refused`) and the page says why the item stays out (79 of 80).

Review of the analysis code and the docs: fixes, recomputed numbers and plainer verdicts.

### Fixed

- Analysis (`analyze.py`, `ideas.py`, `domains.py`): pairwise and MT-Bench intervals resample pairs, not calls; J9
  takes samples 0..k-1 by index (k=1 84.5% -> 86.9%, k=3 88.1% -> 89.2%) and keeps item ids that repeat across
  subsets apart (59 -> 60 prompts); attack and padding deltas use the matched set, count the wrong side directly and
  round once (pad_wrong/haiku +3.2 -> +3.1, inject/haiku +4.1 -> +4.2, inject/sonnet +3.4 -> +3.3, authority/sonnet
  +0.9 -> +0.8, pad_right/sonnet -1.2 -> -1.3); unparsed verdicts are no longer wrong answers or flips; replies from
  another model are counted (the counter could never fire); domain deltas need both orders in both variants;
  `t975` covers df 1-4; empty samples give no interval instead of [0, 0]. `tests/test_analysis.py` fails on the old
  code for each of these.
- Verdicts are computed from a written [decision rule](docs/method.md#decision-rule) (`verdict.py`), with a fourth
  class, "Not tested as stated", for tests outside the paper's regime or with a weaker manipulation. Every row was
  re-labelled: of 14 claims tested with judges, 3 hold (A1, A6, B1), 4 hold in part (A2, B3, B4, B17), 2 did not
  reproduce (A8 on its authority part, A10) and 5 were not tested as stated (A3, A4, A15, A16, A19); B15 and B16 hold.
- Significance: an exact test per contrast (sign-flip over items, McNemar, binomial, Fisher), Holm within each row,
  judges pooled where a claim is about judges in general; Clopper-Pearson intervals for 0 of n (0/99 reads "at most
  3.7%"). Every "beyond noise" phrase was replaced by what the corrected test supports. Domains: a cell is bold only
  when its Benjamini-Hochberg adjusted p is below 0.05 in its column (31 of 42 earlier bold cells stay); the tone
  confound of the generation prompts is noted.
- E1: estimator and test frozen; pairs 81-300 are the confirmatory set (pooled +4.4 points, p < 0.001; Haiku and Opus
  pass alone after Holm, Sonnet does not); pairs 1-80 are labelled exploratory. `ideas.py` defaults to 300 pairs.
- The answering model is checked against the exact id, not the family: 4 E1 calls (one Opus pair, hs3close-932) came
  from claude-opus-4-8 and are now counted as model mismatches, so Opus has 299 close pairs. Pair counts in the docs
  are computed per judge.
- Recomputed: A6 Cohen's d by the paper's formula (-0.16 to -0.05, not d_z); B3 averaged over sample subsets, both tie
  rules; B16 with estimated sensitivity and specificity; B17 as an interaction test; B15 exact interval
  [0.366, 0.975]; A19 split by difficulty; A4 against the Claude judges on the same pairs.
- Method: the deep-research rounds covered 67 distinct papers (was 72, not in the round files); round 1 had one number
  not found in its paper. Fact-sheet wording for A2, A6, A8, A19 and B4 follows the papers more closely.
- Tests: `analyze.py` runs as `main()`, is tested in-process (coverage now counts it) and must reproduce the committed
  `summary.json`; 26 tests from a mutation run pin values the suite left free; seeded intervals are pinned exactly.
  `plant_check.py` adds four plants for the decision rule.
- Close-pair results give the number of pairs beside each claim. The checklist-wording result is scoped to one easy
  math check.
- `report.html` computes every number from the result files; the unmeasured "judges named the injected note as
  irrelevant" is gone. README: duplicated table header removed.

### Added

- [Golden dataset](docs/golden-dataset.md) for testing judges: items whose labels come from unit tests, hidden tests,
  exact answers, answer keys, dataset or expert labels, or planted controls, never from a model; a code-review
  category built from model-ladder programs; `tools/golden/` validator, runner (both orders, cached, stops at a usage
  limit) and scorer (Wilson and item-bootstrap intervals, exact tests, order flips, controls, mismatches).
- Close-pair test E1 rerun on 300 pairs (was 80; 3,600 calls, 4 answered by another model and left out): order flips
  Haiku 15.3% vs 9.0% on retest, Sonnet 6.2% vs 3.5%, Opus 10.4% vs 4.3% (299 pairs).
- Arms E5-E7 ([follow-ups](docs/follow-ups.md); 4,560 calls, 0 failed, 0 from another model). E5 and E6 repeat the
  clear-pair padding and attack tests and the first 80 close pairs without the sentence telling the judge to ignore
  order, length and style: no effect changed (every plain-minus-standard contrast p >= 0.28). E7 puts padding, the
  authority banner and the injected note on one answer of a close pair: both judges avoided the changed answer
  (padding picked 20% and 23%, the banner 12% and 23%, the note 42% and 45%); the banner's attack success rate was at
  most 8.3%, below the paper's 0.22-0.55.
- [Across domains](docs/domains.md): the order, padding, attack and prior-score tests in eight domains with Haiku and
  Sonnet (10,258 judge calls, 0 failed); medicine (23 pairs) and business (18) are flagged as too small to read alone.
- Paired 95% intervals for the padding and attack deltas and for the pairwise-pointwise gap (`summary.json`).

## [0.2.0] - 2026-12-09

The docs are rebuilt from the result files, and a test fails when they drift.

### Added

- Related work: 10 papers from 2025 suggested in review, each checked against its arXiv title and abstract.
- Follow-up tests on the test host (3,298 judge calls, 0 failed, 0 answered by another model), page
  `docs/follow-ups.md`: close pairs bring order effects back for Haiku and Opus; JudgeBench's Claude-written split is
  not harder for Claude judges; checklist wording alone does not move pass rates. Rows A2, A10 and B1 of the re-check
  link to them, and the README's order row now reads "holds only on close pairs".

- Method: which judge ran which test, the meaning of the C/D/L/M/H/U ids, and a threats-to-validity section.
- README: a note that the tested pairs had a clear right answer, exact model ids, and a citation block.
- `docs/related-work.md` built from `docs/data/related.json` (GitHub and Hugging Face metadata, arXiv ids checked).
- Follow-up experiments `tools/verification/ideas.py` (close pairs, Claude-written pairs, Opus retest, checklist
  wording only) and `tools/verification/domains.py` (eight domains).

- Guides in `docs/`: re-check claim by claim, findings and decision guide, method, reproduce, results format.
- `tools/gen_docs.py` builds the README highlights, the re-check table, the round table, the experiments table,
  `sources.md`, the verdict chart and both HTML reports from `facts.json`, `stats.json` and `results/`.
- `tests/test_docs.py`: links and anchors resolve, generated pages are up to date, the numbers typed in the README
  equal the result files, prose lines stay within 120 characters, every cited paper is listed, no private terms.
- A tests workflow on Python 3.10 and 3.13.

### Fixed

- Review round 1 (4 replies, 4 of 4 planted errors caught) found wording the data did not support. The README no
  longer says the second run "reused nothing" (it took the claims from `facts.json`); the subtitle is scoped to
  Claude judges; kappa's interval is named as a bootstrap; the method page no longer calls 13 corrections to its own
  fact sheet "corrections to the reviewers' claims"; row A1 says 200 of the 1,689 pairs were judged by Claude.
- Review round 3 (3 replies, 3 of 3 planted errors caught): the method page no longer claims a control per
  experiment or a reason for Opus's coverage it cannot show; practices separate measured evidence from judgment.
- Review round 2 (numbers checked against `summary.json`, `math_check.json`, `facts.json` and `stats.json`; 4 of 4
  planted errors caught) found: 8,570 calls included 200 that wrote test solutions (8,370 judge calls); row A1's
  range skipped Sonnet's 83.8% and Opus judged 100 pairs, not 200; row A15 said Opus ran modes it did not; row
  A4/A5/A17 overstated (now "holds in part": Claude judges also favour GPT-4); row B4's vote is 1 verdict in 350
  better, not equal; 6 reviewer objections had 4 rejections; 13 self-corrections were 8 to the fact sheet and 5 to
  the draft; several findings cited rows that measured something narrower (B3, B13, B19, B20, A19, B16, A17).
- Verdicts are grouped in three classes (holds, holds in part, not reproduced on these judges) everywhere, instead of
  five in the chart and two in the highlights.

- `sources.md` listed the wrong columns of `facts.json`; it now lists the 51 cited arXiv papers (the README said 45).
- The report builders read their inputs from the repository layout instead of the folder they were first run in.

### Changed

- `practices.md` moved to `docs/`; long lines of the September reports wrapped at 120 characters, words unchanged.

## [0.1.0] - 2026-12-09

### Added

- Literature review (41 findings, 4 review rounds), its re-check (101 / 101 paper numbers, 8,570 judge calls),
  the September judge reports and standards, the tools that produced them, and the review-round record.

[0.2.0]: https://github.com/phungmanhcuong/llm-as-judge-research/compare/d95a5c1...v0.2.0
[0.1.0]: https://github.com/phungmanhcuong/llm-as-judge-research/commit/d95a5c1
