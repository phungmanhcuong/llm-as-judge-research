# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-09

The docs are rebuilt from the result files, and a test fails when they drift.

### Added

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
