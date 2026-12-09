# Practices for LLM judges

The working rules that came out of this research and the earlier measurements in `reports/2026-09/`. Each rule
names the measurement behind it.

## Building the judge

1. **Prove the judge can tell good from bad before tuning it.** Include a known-bad control in every evaluation:
   a judge that passes it is rubber-stamping.
2. **Contrast examples plus a rubric beat either alone.** On SummEval coherence (gpt-4o-mini, 480 held-out items,
   cluster bootstrap): rubric + contrast examples +0.104 [+0.038, +0.176] Spearman; examples alone +0.069;
   random examples +0.037 (interval touches 0); rubric alone +0.016 (noise floor); the judge's own rubric -0.023.
   Try ensembling and linear calibration before anything elaborate. ([rubric induction](reports/2026-09/rubric-induction.md))
3. **A rubric that reads right is not a rubric that works.** A strong model wrote the correct SummEval policy;
   alone it gave +0.016 because the zero-shot judge awarded 0 top scores out of 480 (gold: 71). Two contrast pairs
   raised it to +0.104. Measure every rubric on held-out data and expect to add examples or a scale anchor.
4. **Hidden-state methods need the weights.** Readouts across layers cannot run over any API; logprob scoring
   needs `logprobs`, which some APIs do not expose. ([internal representations](reports/2026-09/lager-internal-representations.md))

## Using the judge

5. **Separate the arguer from the judge.** Whoever writes the assertion decides the verdict. An adversarial
   critic may only print observed values; a separate judge rules on the source plus those values. In a blind
   control one defect apart, a critic writing its own asserts condemned correct code 2 of 2 times.
6. **Ask for confidence and a flag on every citation.** Self-review re-confirmed a fabricated citation; the
   instruction "state your confidence and flag any result you cannot verify" caught it. Still verify every
   citation, constant and attribution against the primary source.
7. **Strip prior scores, attempt numbers and model names** from what the judge sees in a revision loop
   (anchoring reproduced: [re-check](reports/2026-12-verification/report.html), row A6).
8. **Pin and re-validate.** Pin the judge model version, prompt, rubric, parser and decoding settings; re-run the
   validation set after any change.
9. **Validate on enough items.** 50-100 items per class, double-labelled; report sensitivity, specificity and
   abstentions with intervals, and bias-correct pass rates.

The full decision guide (which judge for which task, loop design, monitoring) is in
[findings.md](reports/2026-12-deep-research/findings.md).
