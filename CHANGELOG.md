# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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
- Verdicts: A2 "Holds in part (close pairs only)"; A19 and B4 "Not reproduced"; B17 "Holds in part"; A3 says no
  preference was detected and what is ruled out; A4 names Opus (n = 26) as the only judge beyond noise; A16 is scoped
  to 80 clear pairs; A6 leads with the raw shift and labels d_z; B1 is about the checklist's criteria. Counts are split:
  14 claims tested with judges (3 hold, 5 in part, 6 not reproduced) and 2 statistical claims recomputed (B15, B16).
- Close-pair results give the number of pairs beside each claim. The checklist-wording result is scoped to one easy
  math check.
- `report.html` computes every number from the result files; the unmeasured "judges named the injected note as
  irrelevant" is gone. README: duplicated table header removed.

### Added

- [Golden dataset](docs/golden-dataset.md) for testing judges: items whose labels come from unit tests, hidden tests,
  exact answers, answer keys, dataset or expert labels, or planted controls, never from a model; a code-review
  category built from model-ladder programs; `tools/golden/` validator, runner (both orders, cached, stops at a usage
  limit) and scorer (Wilson and item-bootstrap intervals, exact tests, order flips, controls, mismatches).
- Close-pair test E1 rerun on 300 pairs (was 80; 3,600 calls, 4 failed, 0 from another model): all three judges now
  flip above the noise of asking again (Haiku 15.3% vs 9.0%, Sonnet 6.2% vs 3.5%, Opus 10.4% vs 4.3%); with 80 pairs
  only Haiku and Opus were above it.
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
