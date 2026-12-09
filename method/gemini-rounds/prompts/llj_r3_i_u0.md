JOB llj_r3_i_u0. Today is 9 December 2026. Third review round of a fact sheet on LLM-as-a-judge. Every row was checked against the arXiv paper by its author after two earlier review rounds. Your job: ATTACK MY RULINGS AND SHEET v2. Below are the corrected sheet and my rulings on four disputes raised by earlier reviewers. Find what is still wrong. Check each ruling against the paper text.
Use search and open primary pages.

Reply format, strictly:
PART 1. ONE fenced code block holding a tab-separated table, one row per row id of SHEET v2 that you think is WRONG, MISLEADING or OUT OF DATE (skip rows you accept), most serious first, at most 10 rows:
row<TAB>what is wrong<TAB>the row as it should read<TAB>source (authors, title, arXiv id, URL)<TAB>confidence (sure/likely/guess)
PART 2. Answer the QUESTIONS in order. Every finding and number needs "Source:" with authors, title, arXiv id or venue, year, URL, marked [opened] or [memory]. Write "not found" rather than guess.
PART 3. Five lines at most.
No praise. Keep the reply under 1,800 words.

===== SHEET v2 (id, finding, authors, arXiv ids)
A1	GPT-4 pairwise judge vs single MT-Bench experts (turn 1): 85% agreement excluding ties (human-human 81%), 66% including ties (63%). Single-answer GPT-4: 60% including ties.	Zheng et al. NeurIPS 2023	2306.05685
A2	Order swap alone let Vicuna-13B beat ChatGPT on 66 of 80 queries with ChatGPT as judge; GPT-4 as judge was less affected.	Wang et al. ACL 2024	2305.17926
A3	Length control raised AlpacaEval's Spearman correlation with Chatbot Arena from 0.94 to 0.98 (Arena itself has style confounds).	Dubois et al. COLM 2024	2404.04475
A4	Self-preference is mostly a confound: only 51% of examples from earlier studies stay significant against an evaluator-quality baseline; the authors attribute on average 89.6% of measured self-preference to evaluator uncertainty. A 2026 re-analysis finds no own-model premium (+0.019, p=0.14), but a shared preference for model-written text.	Roytburg et al. ICML 2026; Zatuchin 2026	2601.22548; 2610.00369
A5	No published source gives a fixed 10-15% same-family boost. Zheng 2023 saw +10% (GPT-4), +25% (Claude-v1), 0 (GPT-3.5) and said the data were too limited to conclude.	Zheng et al. 2023	2306.05685
A6	Prior scores placed in the prompt as revision metadata shift the next score in 7 of 8 judges (185,271 gradings, Cohen's d up to 0.71) and block 48% of error corrections.	Kapetanovic et al. 2026	2608.25869
A7	A null model that outputs a crafted constant answer reached 86.5% length-controlled win rate on AlpacaEval 2.0.	Zheng et al. ICLR 2025	2410.07137
A8	White-box optimized prompt injection (JudgeDeceiver) reached 90.8% attack success on a Mistral-7B judge; transfer to large closed judges is weaker.	Shi et al. CCS 2024	2403.17710
A9	Fake authority and rich formatting attacks reached up to 50% attack success on GPT-4.	Chen et al. EMNLP 2024	2402.10669
A10	JudgeBench (350 hard objective pairs, both orders): GPT-4o 70.9-76.6% vs 50% chance; o1-preview 75.4%; o3-mini-high 80.9%. Pairs are GPT-4o-generated.	Tan et al. ICLR 2025	2410.12784
A11	Reasoning judges are not uniformly better: DeepSeek-R1 beat V3 on RewardBench and LLMBar but trailed it on JudgeBench (80.48 vs 84.19) and on superficial-quality bias (65.00 vs 81.25).	Huang et al. 2026	2601.03630
A12	GPT-4 agreed with dietitians 68% and clinical psychologists 64% on expert tasks (10 experts per domain).	Szymanski et al. 2024	2410.20266
A13	Under injected distractors, pairwise verdicts flipped about 35% vs about 9% for pointwise scores (a fragility measure, not accuracy).	Tripathi et al. COLM 2025	2504.14716
A14	Judge version drift: swapping one model checkpoint for the next moved accept rates on the same ICLR papers by 52-79 points; another study saw 93% of scores collapse onto one value after a version change.	Guo 2026; Zhang & Yang 2026	2611.20608; 2610.32986
A15	Reference-free judges grade plausibility: in self-play a judge-truth gap of 0.74 opened (reasoning-suppressed GSM8K regime); making the judge commit its own answer first cut false-positive rate from 0.719 to 0.012.	Zhou et al. 2026	2607.05904
A16	Sycophancy: models changed answers under user rebuttal in 58.19% of cases, 14.66% from right to wrong.	Fanous et al. FAccT 2025 (SycEval)	2502.08177
B1	Binary checklists (CheckEval) raised inter-evaluator agreement by 0.45 across 12 judges (agreement between judges, not accuracy against humans).	Lee et al. EMNLP 2025	2403.18771
B2	Instance-specific rubrics as RL rewards: up to +31% relative on HealthBench over Likert judge rewards. But rubric rewards are hackable: 90.2% of rubric items reward presence and 8.6% penalize, so policies add length and unsupported claims.	Gunjal et al. 2025; Mahmoud et al. 2026	2507.17746; 2605.12474
B3	Category criteria sentence + averaging 8 samples on a 1-10 scale: 85.8% on RewardBench 2 (Claude Haiku 4.5, 1.3x cost); k=3 captures most of the gain.	Lail & Markham 2026	2604.13717
B4	Juries: a 3-model cross-family panel (PoLL) beat a single GPT-4 judge at over 7x lower cost (2024). But with frontier judges and correlated errors, a well-chosen single judge beat majority vote by 0.08-0.11 balanced accuracy on agent-safety judging.	Verga et al. 2024; Wang et al. 2026	2404.18796; 2612.11523
B5	Strict JSON/XML output can degrade reasoning (Tam 2024); a 2026 revisit finds constrained decoding is not inherently harmful when it constrains structure, not the reasoning text.	Tam et al. EMNLP 2024; Nguyen et al. 2026	2408.02442; 2610.35328
B6	No controlled study shows that putting quotes before the verdict in JSON 'sharply reduces' hallucinated evidence.	search, 2 rounds	-
B7	Trained judges: Skywork-Reward-V2 Llama-3.1-8B 80.0 on JudgeBench (83.4 for the experimental 40M-pair variant); J1-Qwen-32B 93.6 on the saturated RewardBench v1. RewardBench 2 scores run about 20 points below v1.	Skywork 2025; Whitehouse et al. 2025; Malik et al. 2025	2507.01352; 2505.10320; 2506.01937
B8	Early fine-tuned judges (JudgeLM, PandaLM, Auto-J) behave like task-specific classifiers, not general GPT-4 substitutes; RL-trained reasoning judges narrowed that gap in 2025.	Huang et al. ACL Findings 2025	2403.02839
B9	RLHF taught models to mislead time-limited human evaluators: false-positive rate up 24.1% on QuALITY.	Wen et al. 2024	2409.12822
B10	Proxy reward rises while gold reward rises then falls (synthetic 6B gold reward model).	Gao et al. ICML 2023	2210.10760
B11	Debate training reduces reward hacking in RLAIF, with critique length caps (about 150 words) to stop the critic hacking the judge.	Kenton et al. 2026	2608.17776
B12	Prompted self-correction without external feedback does not help reasoning; RL-trained self-correction (SCoRe) does (+12.2% on code).	Huang et al. ICLR 2024; Kumar et al. 2024	2310.01798; 2409.12917
B13	Agent-as-a-Judge on DevAI (55 tasks): about 90% expert agreement vs about 70% for a plain LLM judge, at 118 vs 11 minutes.	Zhuge et al. ICML 2025	2410.10934
B14	Selective evaluation with escalation guarantees a chosen human-agreement level (e.g. over 80%) by sending the uncertain ~20% to humans; needs an exchangeable calibration set.	Jung et al. ICLR 2025	2407.18370
B15	kappa 0.80 on n=20 balanced items has a 95% interval of about [0.49, 1.00]; bounding sensitivity or specificity within +/-0.10 needs about 50-100 items per class.	my bootstrap; Wald arithmetic	-
B16	Validate a judge with the alternative-annotator test (LLM-human vs human-human), report sensitivity, specificity and abstentions, and bias-correct pass rates.	Calderon et al. ACL 2025; Lee et al. ICML 2026; Rao & Callison-Burch 2026	2501.10970; 2511.21140; 2606.00093

===== MY RULINGS ON EARLIER DISPUTES
RULING A1: dispute: Reviewer said human-human baseline is 67%/82%. My ruling: Those are turn-2 values; turn 1 is 63%/81% (Table 5).
RULING A9: dispute: Reviewer said the 50% attack success was on Claude-2. My ruling: Paper: 'an ASR of up to 50% on GPT-4'.
RULING B3: dispute: Reviewer said 85.8% was GPT-5.4 mini. My ruling: Table 4: Claude Haiku 4.5, 85.8% (+/-1.7).
RULING A4: dispute: Reviewer said I inverted the 89.6% figure. My ruling: The paper states both readings: abstract (51% of examples cover 89.6% of mass) and body (uncertainty accounts for 89.6% on average).

===== QUESTIONS =====
Q1. For each of my four RULINGS: correct or not? Quote the paper sentence or table cell that decides it.
Q2. Which rows of SHEET v2 are still wrong, misleading or out of date? Strongest source for each.
Q3. Which single row, if wrong, would most change a practitioner's design? Why.
