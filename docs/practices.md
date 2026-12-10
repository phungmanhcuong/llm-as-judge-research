# Practices for LLM judges

The working rules that came out of this research and the earlier measurements in `reports/2026-09/`.
Each rule names its evidence.

| Kind of evidence | Meaning | Weight |
|---|---|---|
| measured here | a result file in this repository; the numbers are in the linked table | checked by tests ([evidence](evidence.md)) |
| papers | findings of the literature review ([findings](findings.md)) | each number was searched in the paper |
| September report | a report in `reports/2026-09/`; its raw data is not in this repository | unverified here |
| *internal* | an earlier internal test whose data is not published | weaker |
| *judgment* | a recommendation that nothing measured | weakest |

## Before using a judge

| # | Rule | Why | Basis |
|---|---|---|---|
| 1 | **Use code where code can check.** If tests, a schema or a parser can decide the output, use them | a judge is for what code cannot check | *judgment*; finding C2 in [findings](findings.md#conclusions) |
| 2 | **Expect a reward or stop rule to be gamed.** Keep held-out deterministic tests and untimed human audits beside the judge ([monitoring](findings.md#monitoring)) | proxy scores rise while true quality peaks and falls, and both multi-family judges and time-limited humans are fooled | papers; findings C5, B10, A15, B9 |

## Building the judge

| # | Rule | Why | Basis |
|---|---|---|---|
| 3 | **Prove the judge can tell good from bad before tuning it.** Include a known-bad control in every evaluation | a judge that does not reject it is rubber-stamping | measured here: the J1C control in the [re-check](recheck.md) (an empty answer must lose at least 95% of the time); finding C1 |
| 4 | **Contrast examples plus a rubric beat either alone.** Try ensembling and linear calibration before anything elaborate (*judgment*, not measured here) | see the table below | September report: [rubric induction](../reports/2026-09/rubric-induction.md) |
| 5 | **A rubric that reads right is not a rubric that works.** Measure every rubric on held-out data and expect to add examples or a scale anchor | a strong model wrote the correct SummEval policy; alone it gave +0.016 because the zero-shot judge awarded 0 top scores out of 480 (gold: 71). Two contrast pairs raised it to +0.104 | September report: [rubric induction](../reports/2026-09/rubric-induction.md) |
| 6 | **Hidden-state methods need the weights.** | readouts across layers cannot run over hosted chat APIs; logprob scoring needs `logprobs`, which some APIs do not expose | September report: [internal representations](../reports/2026-09/lager-internal-representations.md) |
| 7 | **Treat the checklist or rubric as part of the judge.** Validate the judge and its checklist together | the same correct solutions passed or failed depending on which criteria the checklist named | measured here: row B1 in the [re-check](recheck.md#b1-c4); numbers in [the short answer](../README.md#the-short-answer), rule 3 |

Rule 4, on SummEval coherence (gpt-4o-mini, 480 held-out items, cluster bootstrap). September report, unverified here:

| Condition | Change in Spearman correlation | 95% interval | Note |
|---|---|---|---|
| rubric + contrast examples | +0.104 | [+0.038, +0.176] | |
| examples alone | +0.069 | | |
| random examples | +0.037 | | interval touches 0 |
| rubric alone | +0.016 | | noise floor |
| the judge's own rubric | -0.023 | | |

## Using the judge

| # | Rule | Why | Basis |
|---|---|---|---|
| 8 | **Separate the arguer from the judge.** An adversarial critic may only print observed values; a separate judge rules on the source plus those values | whoever writes the assertion decides the verdict. In a blind control one defect apart, a critic writing its own asserts condemned correct code 2 of 2 times | *internal*, 2 trials |
| 9 | **Ask for confidence and a flag on every citation.** Still verify every citation, constant and attribution against the primary source | self-review re-confirmed a fabricated citation; the instruction "state your confidence and flag any result you cannot verify" caught it | *internal*, one case |
| 10 | **Strip prior scores from what the judge sees in a revision loop.** Hiding attempt numbers (a similar anchoring cue) and model names (a self-preference cue, finding A17) is *judgment*, not measured here | a low prior score lowered the next score on all three judges | measured here: [re-check](recheck.md#a6) row A6; numbers in [the short answer](../README.md#the-short-answer), rule 4 |
| 11 | **Pin and re-validate.** Pin the judge model version, prompt, rubric, parser and decoding settings; re-run the validation set after any change | version drift | papers: finding A14 supports pinning the model (not testable here); pinning the rest is *judgment* |
| 12 | **Validate on enough items.** 50-100 items per class, double-labelled; report sensitivity, specificity and abstentions with intervals. Bias-correct pass rates only from about 50 labelled items per class | see the table below | measured here: rows B15 and B16 in the [re-check](recheck.md#b15-c6), recomputed |
| 13 | **Show close pairs in both orders and count a flip as a tie.** | on pairs with a clear right answer a swap flips no more verdicts than asking again; on close pairs it flips more | measured here: row A2 in the [re-check](recheck.md#a2-d4) and test E1 in the [follow-ups](follow-ups.md#e1-order-flips-on-close-pairs); numbers in [the short answer](../README.md#the-short-answer), rule 5, and [what held](../README.md#what-held-and-what-did-not) |

Rule 12, a simulation that estimates sensitivity and specificity from labelled items and then corrects the pass rate.
With 20 items per class the corrected rate was further from the truth than the raw one, and its interval must include
the error of those estimates:

| Labelled items per class (n) | Root mean square error, corrected rate (score) | Root mean square error, raw rate (score) | Evidence |
|---|---|---|---|
| 20 | 0.161 | 0.121 | [`math_check.json#B16_estimated_rates.rows.0.{m_per_class,rmse_corrected,rmse_raw}`](../reports/2026-12-verification/results/math_check.json) |
| 50 | 0.087 | 0.121 | [`math_check.json#B16_estimated_rates.rows.1.{m_per_class,rmse_corrected,rmse_raw}`](../reports/2026-12-verification/results/math_check.json) |
| 100 | 0.062 | 0.120 | [`math_check.json#B16_estimated_rates.rows.2.{m_per_class,rmse_corrected,rmse_raw}`](../reports/2026-12-verification/results/math_check.json) |

The full decision guide (which judge for which task, loop design, monitoring) is in
[findings](findings.md).
