# Practices for LLM judges

The working rules that came out of this research and the earlier measurements in `reports/2026-09/`. Each rule
names its evidence: a result file or report in this repository, the papers in [findings](findings.md), or an earlier
internal test whose data is not published here (marked *internal*; treat those as weaker).

## Before using a judge

1. **Use code where code can check.** If tests, a schema or a parser can decide the output, use them; a judge is
   for what code cannot check (*judgment*; finding C2 in [findings](findings.md#conclusions)).
2. **Expect a reward or stop rule to be gamed.** Proxy scores rise while true quality peaks and falls, and
   both multi-family judges and time-limited humans are fooled (papers; findings C5, B10, A15, B9). Keep held-out
   deterministic tests and untimed human audits beside the judge ([monitoring](findings.md#monitoring)).

## Building the judge

3. **Prove the judge can tell good from bad before tuning it.** Include a known-bad control in every evaluation:
   a judge that does not reject it is rubber-stamping. Evidence: the J1C control in the [re-check](recheck.md) (an empty
   answer must lose at least 95% of the time) and finding C1.
4. **Contrast examples plus a rubric beat either alone.** On SummEval coherence (gpt-4o-mini, 480 held-out items,
   cluster bootstrap): rubric + contrast examples +0.104 [+0.038, +0.176] Spearman; examples alone +0.069;
   random examples +0.037 (interval touches 0); rubric alone +0.016 (noise floor); the judge's own rubric -0.023.
   Try ensembling and linear calibration before anything elaborate (*judgment*, not measured here). ([rubric
   induction](../reports/2026-09/rubric-induction.md))
5. **A rubric that reads right is not a rubric that works.** A strong model wrote the correct SummEval policy;
   alone it gave +0.016 because the zero-shot judge awarded 0 top scores out of 480 (gold: 71). Two contrast pairs
   raised it to +0.104. Measure every rubric on held-out data and expect to add examples or a scale anchor.
6. **Hidden-state methods need the weights.** Readouts across layers cannot run over hosted chat APIs; logprob scoring
   needs `logprobs`, which some APIs do not expose. ([internal
   representations](../reports/2026-09/lager-internal-representations.md))

7. **Treat the checklist or rubric as part of the judge.** The same correct solutions passed 0% or 99-100%
   depending on which criteria the checklist named; validate the judge and its checklist together. Evidence:
   row B1 in the [re-check](recheck.md#b1-c4).

## Using the judge

8. **Separate the arguer from the judge.** Whoever writes the assertion decides the verdict. An adversarial
   critic may only print observed values; a separate judge rules on the source plus those values. In a blind
   control one defect apart, a critic writing its own asserts condemned correct code 2 of 2 times (*internal*, 2
   trials).
9. **Ask for confidence and a flag on every citation.** Self-review re-confirmed a fabricated citation; the
   instruction "state your confidence and flag any result you cannot verify" caught it (*internal*, one case).
   Still verify every citation, constant and attribution against the primary source.
10. **Strip prior scores from what the judge sees in a revision loop.** Evidence: a low prior score lowered the next
    score on all three judges (exact test p < 0.001 pooled; [re-check](recheck.md) row A6). Hiding attempt numbers (a
    similar anchoring cue) and model names (a self-preference cue, finding A17) is *judgment*, not measured here.
11. **Pin and re-validate.** Pin the judge model version, prompt, rubric, parser and decoding settings; re-run the
    validation set after any change. Evidence: version drift in finding A14 supports pinning the model (papers; not
    testable here); pinning the rest is *judgment*.
12. **Validate on enough items.** 50-100 items per class, double-labelled; report sensitivity, specificity and
    abstentions with intervals. Bias-correct pass rates only from about 50 labelled items per class: with 20, the
    corrected rate was further from the truth than the raw one in a simulation that estimates both rates (root mean
    square error 0.161 against 0.121), and its interval must include the error of those estimates. Evidence: rows
    B15 and B16 in the [re-check](recheck.md), recomputed.

13. **Show close pairs in both orders and count a flip as a tie.** On pairs with a clear right answer (n = 175),
    swapping the order flipped 2.3-5.1% of verdicts, no more than asking again. On close pairs (300; 299 for Opus),
    Haiku flipped 15.3%, Sonnet 6.2% and Opus 10.4%, against 9.0%, 3.5% and 4.3% when asked again. On pairs 81-300,
    judged after the test was fixed, the swap added 4.4 points pooled over the judges (exact test, p < 0.001); Haiku
    and Opus pass alone after Holm's correction, Sonnet does not. Evidence: row A2 in the
    [re-check](recheck.md#a2-d4) and test E1 in the [follow-ups](follow-ups.md#e1-order-flips-on-close-pairs).

The full decision guide (which judge for which task, loop design, monitoring) is in
[findings](findings.md).
