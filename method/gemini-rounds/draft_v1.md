## Conclusions
C1. An LLM judge is a noisy, biased and attackable instrument. It is useful where its agreement with experts has been measured and is good enough for the decision, and dangerous where it is optimized against (A7, A8, A15, B2, B9, B10).
C2. Use a deterministic check whenever the output can be checked by code, tests or a schema. On hard objective pairs a general non-reasoning judge is near chance (A10), and reasoning judges help but are not uniformly better (A10, A11).
C3. The biases that change a design are order and distractor effects (A2, A13), length and formatting (A3, A9), prior-score anchoring (A6), plausibility grading without a reference (A15) and version drift (A14). Same-family self-preference is smaller and partly a confound (A4, A5), though some judges still show it after quality control (A17); there is no fixed 10-15% figure.
C4. Checklists make judges agree with each other (B1), but the checklist's content decides the result (B1) and presence-only rubrics are hackable when optimized (B2). Write penalty items and audit the checklist itself.
C5. A judge used as a loop's stop rule or as a reward will be gamed: proxy scores rise while true quality peaks and falls (B10), and judges and time-limited humans both get fooled (A15, B9). The defense is a held-out check the loop never sees, plus human audits.
C6. Validating a judge on 15-20 items cannot certify anything: kappa 0.80 at n=20 has a 95% interval of about [0.49, 1.00] (B15). Use 50-100 items per class, compare against human-human agreement (B16), and report sensitivity, specificity and abstentions.

## Decision guide
D1. Output checkable by code, tests or schema: deterministic check, no LLM judge (C2; A10).
D2. Objective but hard to check (proof, factual claim): reasoning judge given a reference answer, or one that commits its own answer first; escalate disagreements to humans (A10, A15, B14, B18).
D3. Open-ended document quality: pointwise scoring on a binary checklist with penalty items, a criteria sentence, 3 samples averaged, validated against experts (B1, B2, B3, A13, B16).
D4. Comparing two system versions: pairwise with both orders, ties on flips, length control, and spot checks for formatting attacks (A1, A2, A3, A9, B17).
D5. Agent trajectories: an agent judge that inspects files, logs and tests beats a text-only judge (about 90% vs 70% on DevAI), at about 10x the time (B13).
D6. Safety screening: one validated, pinned judge hardened against injection, with escalation; do not assume a majority vote is safer (A8, B4, B14).
D7. Judge as RL reward or loop stop rule: verifiable rewards where possible; otherwise balanced rubrics, prior scores stripped, capped critiques, and held-out audits (B2, A6, B11, B10).

## Agent-loop design (generator, critic, judge revising documents or code)
L1. The judge sees the current draft and the task's requirements and sources. It does not see prior scores, attempt numbers or earlier critiques (A6), author or model names (A4, A17), or the generator's self-assessment.
L2. The generator gets back deterministic failures and short critiques of failed checklist items (about 150 words; B11), not the scalar score or the full rubric (B2).
L3. Each revision brings in something from outside the loop: new tests, retrieved sources, user constraints. A closed generator-critic loop collapses semantically and does not self-correct (arXiv 2605.17193; B12).
L4. Cap revisions at 3 (judgment). Stop on: all deterministic checks pass and the judge accepts; or high variance across judge samples (escalate); or length growing without fixing a failed check (B2).
L5. Pin the judge model version and re-validate on every change (A14).
L6. Log every draft, check output, per-item verdict, abstention, judge sample variance, length and model version (B16).
L7. Humans: a 50-100 per-class validation set before use and after each judge change (B15, B16); escalated items at run time (B14); a periodic blind audit of accepted outputs (B9).

## Monitoring
M1. Judge pass rate vs a held-out check the loop never sees (tests, a frozen anchor set, a rubric-free judge): a widening gap means gaming (A15, B2). Thresholds: judgment.
M2. Length and claim count rising across revisions without new verified facts (B2).
M3. Similarity between successive revisions or across runs rising while wording changes (arXiv 2605.17193). In our own test, a cosine cut-off of 0.90 with MiniLM caught 0 of 6 paraphrases, so any threshold must be calibrated on local pairs (the earlier semantic-collapse test).
M4. Blind re-scoring of a sample of accepted outputs with all metadata stripped; a rising flip rate means anchoring or drift (A6, A14).

## The chatbot's Hybrid Verifier, corrected
H1. Keep: deterministic hard gates first (D1).
H2. Replace the score indicator(gates) x (0.3 soft + 0.7 judge): report gate failures, soft rules and judge verdicts separately; the 0.3/0.7 weights have no source (judgment; B16).
H3. Replace "judge from another family because same-family judges score 10-15% higher": no such figure exists (A5); choose the judge by measured agreement on your own validation set; cross-family is a cheap hedge, not a fix (A4, A17, B4).
H4. Keep atomic criteria but make them binary with penalty items, and score omitted criteria as FAIL (B1, B2; the earlier semantic-collapse test bug H).
H5. Replace "quotes -> reasoning -> verdict in JSON sharply reduces hallucination": unproven (B6). Let the judge reason in free text, then parse verdicts; check every quote verbatim against the document (B5).
H6. Replace "15-20 documents, kappa >= 0.80": 50-100 per class, sensitivity and specificity with intervals, alt-test against human-human agreement (B15, B16).

## Unknown
U1. How well any judge agrees with experts on long design documents or research briefs: no study found (A18 covers long outputs, not design reviews).
U2. Whether solve-first transfers from verifiable tasks to open-ended documents (B18).
U3. Safe revision caps and drift thresholds for agent loops: no published numbers.
