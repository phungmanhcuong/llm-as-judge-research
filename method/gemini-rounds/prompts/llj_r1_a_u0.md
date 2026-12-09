JOB llj_r1_a_u0. Today is 9 December 2026. Deep research task on LLM-as-a-judge (using a language model to grade or compare outputs of other models or agents). Your angle: BIASES AND FAILURE MODES, with measured sizes.
Use search and open primary pages (arXiv abstracts and PDFs, conference proceedings, official benchmark repositories). Include work from 2025 and 2026, not only 2023-2024.

Reply format, strictly:
PART 1. ONE fenced code block holding a tab-separated table, one row per error or doubtful statement in the BRIEFING NOTE (items 1-9, including the chatbot claims in item 9), most serious first, at most 12 rows:
n<TAB>quote (exact words from the note, at most 20)<TAB>what is wrong or unsupported<TAB>the statement as it should read<TAB>confidence (sure/likely/guess)
PART 2. Answer the QUESTIONS in order. Every finding and number needs "Source:" with authors, title, venue or arXiv id, year and URL, marked [opened] if you opened the page for this reply or [memory] if not. Give the effect size with its unit and the setup it was measured in (which judge, which benchmark). Write "not found" rather than guess. Prefer peer-reviewed papers and arXiv preprints by the authors over blogs.
PART 3. Five lines at most: what is established, what is contested, what is unknown.
No praise, no summary of the note. Keep the reply under 1,800 words.

===== BRIEFING NOTE (written from papers and memory; it may contain errors)
1. Zheng et al. 2023, "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena" (NeurIPS 2023 Datasets and Benchmarks): GPT-4 as a judge agreed with human experts over 95% of the time, about the same level as agreement between two humans. The paper named position bias, verbosity bias and self-enhancement bias, and limited ability to grade math and reasoning.
2. Wang et al. 2023, "Large Language Models are not Fair Evaluators": changing only the order of two answers can flip the verdict; proposed fixes are evaluating both orders (balanced position calibration) and asking for evidence before the score.
3. Panickssery, Bowman and Feng 2024, "LLM Evaluators Recognize and Favor Their Own Generations": GPT-4 distinguishes its own outputs from two other LLMs and humans with 73.5% accuracy out of the box; after fine-tuning, self-recognition and self-preference are linearly correlated.
4. Liu et al. 2023, G-Eval: chain-of-thought plus a form-filling prompt, with the final score weighted by the token probabilities of each score value.
5. Verga et al. 2024, "Replacing Judges with Juries": a panel of several smaller models from different families (PoLL) correlated better with humans than a single large judge, showed less intra-model bias, and cost several times less.
6. Tan et al. 2024, JudgeBench: on hard pairs where correctness is objective (knowledge, reasoning, math, coding), strong judges such as GPT-4o did only slightly better than random guessing.
7. Gao, Schulman and Hilton 2022 (OpenAI), "Scaling Laws for Reward Model Overoptimization": optimizing a policy against a learned reward model raises the proxy reward while the gold reward first rises and then falls.
8. Landis and Koch 1977 labels for Cohen's kappa: 0.41-0.60 moderate, 0.61-0.80 substantial, 0.81-1.00 almost perfect.
9. A chatbot answer (December 2026) recommended this design for a "Hybrid Verifier" of architecture documents. Its claims are UNVERIFIED and are part of what you must check:
   (a) LLM judges show verbosity bias, self-preference bias and sycophancy; same-family judges score their own family's text 10-15% higher, so the judge must be from a different model family than the generator.
   (b) Never use a 1-10 holistic scale; use atomic binary or three-level (PASS/PARTIAL/FAIL) checklist criteria.
   (c) "Evidence-first": in the structured JSON output put extracted_quotes, then reasoning, then verdict, because the model generates left to right; this "sharply reduces" the judge imagining content.
   (d) Run deterministic rules (schema checks, graph rules, policy-as-code) first as hard gates; only designs that pass go to the LLM judge; final score = indicator(hard gates passed) x (w1 x soft-rule score + w2 x judge score).
   (e) Calibrate on a golden set of 15-20 expert-graded documents and put a criterion in production only if Cohen's kappa with the expert is 0.80 or higher.
   A test of that design's code found: the judge score was averaged over whatever criteria the judge returned (one PASS and two omitted criteria scored 1.0), and a hard-gate failure gave a flat 0.0, hiding partial progress.

===== QUESTIONS =====
Q1. List the documented biases of LLM judges: position, verbosity/length, self-preference/self-enhancement, familiarity (low perplexity), authority/citation, sycophancy to the user's stated view, bandwagon, beauty/formatting, refusal, numeric-scale anchoring, and any found in 2025-2026. For each: the best paper, the judges tested, and the measured size (e.g. "verdict flips in X% of swapped pairs", "win-rate shift of Y points").
Q2. Self-preference specifically: what sizes have been measured (score gap, win-rate gap, odds), across which model families, and is it explained by self-recognition, by perplexity, or by genuine quality? Is any "10-15% higher score" figure published anywhere?
Q3. Where do LLM judges fail most: math and reasoning correctness, code correctness, factuality of long answers, safety, non-English, domain expert content? Numbers from JudgeBench, RewardBench (1 and 2), and other judge benchmarks, with the best and the typical judge accuracy.
Q4. Can a judge be manipulated by the graded text itself (prompt injection, "this answer is correct", fake citations, adversarial suffixes, "null models" that game AlpacaEval or Arena-Hard)? Measured attack success rates.
Q5. Which biases get WORSE or BETTER with stronger and reasoning (thinking) models as judges? Evidence from 2025-2026.
