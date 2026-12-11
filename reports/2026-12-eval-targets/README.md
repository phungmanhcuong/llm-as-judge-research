# Judging research results, pull requests and multi-step workflows

How well can an LLM judge tell faulty work from clean work, and does a team of judges, a tool-using agent or more
reasoning help? Tested on three testbeds with known answers, 13 judge configurations each, plus five rounds of
research with Muse Ember 1.1 (free, OpenRouter) whose claims were all checked before use.

The tables are generated; this page only points at them. Regenerate:

    python3 tools/eval_targets/report.py --runs <run root> --out reports/2026-12-eval-targets          # results.md
    python3 tools/eval_targets/effort_report.py --runs <run root> --out reports/2026-12-eval-targets   # effort.md
    python3 tools/eval_targets/leak_check.py --json reports/2026-12-eval-targets/leak_check.json
    python3 tools/eval_targets/pred_check.py reports/2026-12-eval-targets

## Testbeds (`testbeds/`, 150 items each, 75 clean and 75 faulty)

| target | faulty items | ground truth | actual items |
|---|---|---|---|
| research results | wrong number, citation mismatch, overclaim, no multiple-comparison correction, CI/p inconsistent, cherry-picked subset | planted into write-ups built from verified result tables and literature notes | 12 errors caught in past drafts |
| pull requests | off-by-one, wrong edge case, unsafe input, missing test, hidden behaviour change | hidden tests: fail on the faulty PR, pass on its clean twin | 7 real bugs from repo history |
| multi-step workflows | skipped check, fabricated tool output, right answer for the wrong reason, silent wrong intermediate | every tool call replayed | 15 failed coding-agent runs (hidden tests) |

Judges see only the item, never the label. Metric: balanced accuracy (mean of faulty recall and clean
specificity); no verdict counts as wrong. Location counts only the first place a judge names.

## Judge configurations

T1 one call; T2 one call per checklist criterion, faulty if any fails; T3 panel of Muse, Claude Haiku 5.5 and Claude
Sonnet 5.5, majority; T4 critic and defender, two turns, adjudicator; T5 lead plans 3-5 checks, one worker per
check, lead decides; T6 Claude Code CLI driven by Muse in a network-off sandbox that can run code and tests.
All at Muse effort max; T1 also at every effort and with Haiku and Sonnet. 39 runs, all 150/150 items, $0.

## Findings ([results.md](results.md), [effort.md](effort.md))

1. **One call is as good as any team.** No configuration beats T1 at max effort with significance on any target
   (exact McNemar, Holm per target). The extra-call teams are never better and sometimes much worse: T2 on PR,
   T5 on PR and research are significantly below T1.
2. **Teams lose on false alarms, not on misses.** T2 and T5 reach 92-100% recall but pass far fewer clean items. On the
   traces ([r5_trace_tests.json](research/r5_trace_tests.json)): on research the any-criterion-fails rule (T2) and a
   lead that keeps a single worker's concern (T5) cause it; on PR it is one criterion, "every change has a test that
   would fail without it", which fails 57% of clean PRs. Those gaps are real, but the testbed calls such PRs clean
   while also having a missing-test fault type: a label-definition problem. Dropping that criterion after the fact
   moves T2 on PR to 83.3% (exploratory).
3. **Reasoning effort barely matters on these testbeds** (T1 minimal to max within about 6 points, no significant
   difference). On the golden set it helps a little, up to xhigh: pairwise and pointwise accuracy rise and order
   flips fall; code review gains most. The SWE ladder is at its ceiling at every effort.
4. **The tool agent T6 does not beat one call** on any target.
5. **Actual items are much harder than simulated ones.** On the 15 failed coding-agent runs and their 15 clean
   counterparts, T1 scores 43-60%; the headline numbers are optimistic for real work.
6. **Muse Ember is a good judge and a poor forecaster.** Its frozen round-4 predictions were 12-22 points too low,
   its 90% intervals held 1-4 of 13 results, and its ranking of the 13 configurations was uncorrelated with the real
   one ([r4_prediction_check.json](research/r4_prediction_check.json)). In round 5 it said so itself. Treat LLM
   evaluation advice as hypotheses to test.

## Checks on the testbeds

- Leak check ([leak_check.json](leak_check.json)): a word-presence classifier, twin-safe 10-fold CV, with a planted
  positive control that it catches. PR and workflow are at chance; research is at 63% (95% CI 55-71) because about
  half of the no-multiple-comparison items reuse one planted sentence. Text length gives at most 57%.
- PR ground truth was rerun independently on sampled faulty and clean twins; the T6 sandbox cannot see hidden tests.
- Weaknesses: one run per configuration (no repeat variance), small actual subsets (12, 14, 30 items), three of the
  four PR code bases were written for the testbed, configurations differ in more than one factor, and cost is
  counted in calls, not tokens.

## Research rounds with Muse Ember (`research/`)

| round | what | check |
|---|---|---|
| R1 | survey of methods and benchmarks per target, two samples | every arXiv id resolved |
| R2 | our citation check | 23 of 66 distinct arXiv ids (35%) point to unrelated papers ([r2_adjudication.json](research/r2_adjudication.json)) |
| R3 | consolidated answer from the verified list | 11 corrected ids all right but all copied from the list given; numbers of 68 of 72 key claims found in the papers ([r3_adjudication.json](research/r3_adjudication.json)) |
| R4 | protocol, red team of our testbeds, frozen predictions | red-team points tested: location shotgun (fixed), word cues (leak check) |
| R5 | review of the real results | its aggregation hypothesis tested on traces: confirmed for research, not for PR |
