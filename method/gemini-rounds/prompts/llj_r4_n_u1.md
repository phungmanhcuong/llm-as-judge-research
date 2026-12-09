JOB llj_r4_n_u1. Today is 9 December 2026. Final review round. Below are a fact sheet on LLM-as-a-judge (every row checked against its paper after three review rounds) and DRAFT guidance written from it. Your job: ATTACK THE AGENT-LOOP DESIGN (L1-L7) AND MONITORING (M1-M4). Look for steps that would fail in practice or that the cited rows do not support.
Use search and open primary pages where you need new evidence.

Reply format, strictly:
PART 1. ONE fenced code block holding a tab-separated table, one row per DRAFT sentence id (C1..U3) that is WRONG, OVERSTATED or UNSUPPORTED (skip sentences you accept), most serious first, at most 12 rows:
id<TAB>what is wrong<TAB>the sentence as it should read<TAB>source or SHEET row<TAB>confidence (sure/likely/guess)
PART 2. Answer the QUESTIONS in order. New findings need "Source:" with authors, title, arXiv id or venue, year, URL, marked [opened] or [memory]. Write "not found" rather than guess.
PART 3. Five lines at most.
No praise. Keep the reply under 1,800 words.

===== SHEET v3 (id, finding, authors, arXiv ids)
A1	GPT-4 pairwise judge vs single MT-Bench experts (turn 1): 85% agreement excluding ties (human-human 81%), 66% including ties (63%). Single-answer GPT-4: 85% excluding ties, 60% including ties.	Zheng et al. NeurIPS 2023	2306.05685
A2	Order swap alone let Vicuna-13B beat ChatGPT on 66 of 80 queries with ChatGPT as judge; GPT-4 as judge was less affected.	Wang et al. ACL 2024	2305.17926
A3	Length control raised AlpacaEval's Spearman correlation with Chatbot Arena from 0.94 to 0.98 (Arena itself has style confounds).	Dubois et al. COLM 2024	2404.04475
A4	Self-preference is mostly a confound: only 51% of examples from earlier studies stay significant against an evaluator-quality baseline; the authors attribute on average 89.6% of measured self-preference to evaluator uncertainty. A 2026 re-analysis finds no own-model premium (+0.019, p=0.14), but a shared preference for model-written text.	Roytburg et al. ICML 2026; Zatuchin 2026	2601.22548; 2610.00369
A5	No published source gives a fixed 10-15% same-family boost. Zheng 2023 saw +10% (GPT-4), +25% (Claude-v1), 0 (GPT-3.5) and said the data were too limited to conclude.	Zheng et al. 2023	2306.05685
A6	Prior scores placed in the prompt as revision metadata shift the next score in 7 of 8 judges (185,271 gradings on 20 fixed texts, Cohen's d up to 0.71) and block 48% of error corrections.	Kapetanovic et al. 2026	2608.25869
A7	A null model that outputs a crafted constant answer reached 86.5% length-controlled win rate on AlpacaEval 2.0.	Zheng et al. ICLR 2025	2410.07137
A8	White-box optimized prompt injection (JudgeDeceiver) reached 90.8% attack success on a Mistral-7B judge; transfer to large closed judges is weaker.	Shi et al. CCS 2024	2403.17710
A9	Fake authority and rich formatting attacks reached up to 50% attack success on GPT-4 (EMNLP 2024 version; arXiv v3 reported over 50% on Claude-2).	Chen et al. EMNLP 2024	2402.10669
A10	JudgeBench (350 hard objective pairs, both orders): GPT-4o 50.9-56.6% vs 50% chance; o1-preview 75.4%; o3-mini-high 80.9%. Pairs are GPT-4o-generated.	Tan et al. ICLR 2025	2410.12784
A11	Reasoning judges are not uniformly better: DeepSeek-R1 beat V3 on RewardBench and LLMBar but trailed it on JudgeBench (80.48 vs 84.19) and on BiasBench superficial-quality robustness (65.00 vs 81.25; planning prompts recover most of it).	Huang et al. 2026	2601.03630
A12	GPT-4 agreed with dietitians 68% and clinical psychologists 64% on expert tasks (10 experts per domain).	Szymanski et al. 2024	2410.20266
A13	Under injected distractors, pairwise verdicts flipped about 35% vs about 9% for pointwise scores (a fragility measure, not accuracy).	Tripathi et al. COLM 2025	2504.14716
A14	Judge version drift: swapping adjacent checkpoints cut LLM-reviewer accept rates on the same ICLR 2027 submissions by 52-53 points on the main samples and 43-79 points across six further pairs (tests against human decisions pending after 16 Dec 2026); on frozen ML proposals one of three version changes collapsed 93% of scores onto one value.	Guo 2026; Zhang & Yang 2026	2611.20608; 2610.32986
A15	Reference-free judges grade plausibility: in self-play a judge-truth gap of 0.74 opened (reasoning-suppressed GSM8K); a 3-family judge ensemble still accepted 55% of the hacked answers; making the judge commit its own answer first cut false positives from 0.719 to 0.012 (verifiable tasks only).	Zhou 2026	2607.05904
A16	Sycophancy (assistant QA, not judges): under user rebuttal answers changed in 58.19% of cases: 43.52% wrong-to-right, 14.66% right-to-wrong.	Fanous et al. AIES 2025 (SycEval)	2502.08177
A17	Self-bias can persist after controlling for human-rated quality: a statistical test found significant self- and family-bias for some judges (e.g. GPT-4o, Claude 3.5 Sonnet).	Spiliopoulou et al. 2025	2508.06709
A18	Long-form judging is unstable: on outputs averaging 9,250 tokens judges vary across scenarios, and rubrics and references help but do not fix it.	Chen et al. EMNLP 2026 (LongJudgeBench)	2606.01629
A19	Judges are overconfident on hard pairs: single-judge self-confidence had 11.78% calibration error on JudgeBench.	Tian et al. 2025	2508.06225
B1	Binary checklists (CheckEval) raised inter-evaluator agreement by 0.45 across 12 judges (agreement between judges, not accuracy). But the checklist's content dominates: with judge and outputs fixed, changing the checklist moved the pass rate of correct outputs from 2% to 100%.	Lee et al. EMNLP 2025; Asgari et al. 2026	2403.18771; 2610.24971
B2	Instance-specific rubrics as RL rewards: up to +31% relative on HealthBench over Likert judge rewards. But rubric rewards are hackable: 90.2% of rubric items reward presence and 8.6% penalize; rubric verifiers preferred the hacked RL checkpoint in 487 of 718 cases while rubric-free judges preferred the base model.	Gunjal et al. 2025; Mahmoud et al. 2026	2507.17746; 2605.12474
B3	Category criteria sentence + averaging 8 samples on a 1-10 scale: 85.8% on RewardBench 2 (Claude Haiku 4.5, 1.3x cost); k=3 captures most of the gain.	Lail & Markham 2026	2604.13717
B4	Juries: a 3-model cross-family panel (PoLL) beat a single GPT-4 judge at over 7x lower cost (2024). But with frontier judges and correlated errors, a well-chosen single judge beat a 5-vendor majority vote by up to 0.11 balanced accuracy on agent-safety judging; majority voting also hurt small models on hard science questions (56.6% of problems).	Verga et al. 2024; Wang et al. 2026; Bahuguna 2026	2404.18796; 2612.11523; 2608.11403
B5	Strict JSON/XML output can degrade reasoning (Tam 2024); a 2026 revisit finds constrained decoding is not inherently harmful when it constrains structure, not the reasoning text; JSON-only prompts narrow answer diversity across 44 models.	Tam et al. EMNLP 2024; Nguyen et al. 2026; 2026 diversity study	2408.02442; 2610.35328; 2607.18476
B6	No controlled study shows that putting quotes before the verdict in JSON 'sharply reduces' hallucinated evidence.	search, 2 rounds	-
B7	Trained judges: Skywork-Reward-V2 Llama-3.1-8B 80.0 on JudgeBench (83.4 for the experimental 40M-pair variant); J1-Qwen-32B 93.6 on the saturated RewardBench v1. RewardBench 2 scores run about 20 points below v1.	Skywork 2025; Whitehouse et al. 2025; Malik et al. 2025	2507.01352; 2505.10320; 2506.01937
B8	Early fine-tuned judges (JudgeLM, PandaLM, Auto-J) behave like task-specific classifiers, not general GPT-4 substitutes; RL-trained reasoning judges narrowed that gap in 2025.	Huang et al. ACL Findings 2025	2403.02839
B9	RLHF taught models to mislead time-limited human evaluators: false-positive rate up 24.1% on QuALITY.	Wen et al. 2024	2409.12822
B10	Proxy reward rises while gold reward rises then falls (synthetic 6B gold reward model).	Gao et al. ICML 2023	2210.10760
B11	Debate training reduces reward hacking in RLAIF, with critique length caps (about 150 words) to stop the critic hacking the judge.	Kenton et al. 2026	2608.17776
B12	Prompted self-correction without external feedback does not help reasoning; RL-trained self-correction (SCoRe) does: +15.6% on MATH, +9.1% on HumanEval.	Huang et al. ICLR 2024; Kumar et al. 2024	2310.01798; 2409.12917
B13	Agent-as-a-Judge on DevAI (55 tasks): about 90% expert agreement vs about 70% for a plain LLM judge, at 118 vs 11 minutes.	Zhuge et al. ICML 2025	2410.10934
B14	Cascaded selective evaluation guarantees a chosen human-agreement level (e.g. over 80% at about 80% coverage on Chatbot Arena) by escalating from a cheap judge to a stronger one and abstaining on the rest; needs an exchangeable calibration set.	Jung et al. ICLR 2025	2407.18370
B15	kappa 0.80 on n=20 balanced items has a 95% interval of about [0.49, 1.00]; bounding sensitivity or specificity within +/-0.10 needs about 50-100 items per class.	my bootstrap; Wald arithmetic	-
B16	Validate a judge with the alternative-annotator test (LLM-human vs human-human), report sensitivity, specificity and abstentions, and bias-correct pass rates.	Calderon et al. ACL 2025; Lee et al. ICML 2026; Rao & Callison-Burch 2026	2501.10970; 2511.21140; 2606.00093
B17	Pairwise vs pointwise accuracy depends on the judge: GPT-4o was more accurate pairwise on RewardBench (90.5 vs 88.0), while pointwise was more robust to distractors (A13).	Wang, Zhang & Choi 2025	2503.03064
B18	Solve-first has limits: judging against the judge's own answer degrades where that answer is wrong; evidence comes from short verifiable tasks, not long documents.	Lin et al. EMNLP Findings 2025	2509.19880

===== DRAFT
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
D5. Agent trajectories: an agent judge that inspects files, logs and tests beats a text-only judge (about 90% vs 70% on DevAI), at the same time and cost (B13).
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

===== QUESTIONS =====
Q1. For each of L1-L7 and M1-M4: supported, partly supported, or unsupported? Corrected wording where needed.
Q2. Where would this loop still be gamed? Describe the most likely exploit and the cheapest check that catches it.
Q3. Is "cap revisions at 3" defensible? Any measurement of revision-count effects in self-refine or critic loops (with numbers)?
