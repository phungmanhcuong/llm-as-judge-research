"""Round 1: deep research on LLM-as-a-judge, four angles, one planted mistake per send.
python3 tools/make_r1.py  (run from the task folder)
Sent: a briefing note from public papers and memory, plus the design claims from a chatbot answer. No private data."""
import json

NOTE = '''BRIEFING NOTE (written from papers and memory; it may contain errors)
1. Zheng et al. 2023, "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena" (NeurIPS 2023 Datasets and Benchmarks): GPT-4 as a judge agreed with human experts over 80% of the time, about the same level as agreement between two humans. The paper named position bias, verbosity bias and self-enhancement bias, and limited ability to grade math and reasoning.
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
'''

FMT = '''Reply format, strictly:
PART 1. ONE fenced code block holding a tab-separated table, one row per error or doubtful statement in the BRIEFING NOTE (items 1-9, including the chatbot claims in item 9), most serious first, at most 12 rows:
n<TAB>quote (exact words from the note, at most 20)<TAB>what is wrong or unsupported<TAB>the statement as it should read<TAB>confidence (sure/likely/guess)
PART 2. Answer the QUESTIONS in order. Every finding and number needs "Source:" with authors, title, venue or arXiv id, year and URL, marked [opened] if you opened the page for this reply or [memory] if not. Give the effect size with its unit and the setup it was measured in (which judge, which benchmark). Write "not found" rather than guess. Prefer peer-reviewed papers and arXiv preprints by the authors over blogs.
PART 3. Five lines at most: what is established, what is contested, what is unknown.
No praise, no summary of the note. Keep the reply under 1,800 words.'''

HEAD = '''JOB %s. Today is 9 December 2026. Deep research task on LLM-as-a-judge (using a language model to grade or compare outputs of other models or agents). Your angle: %s
Use search and open primary pages (arXiv abstracts and PDFs, conference proceedings, official benchmark repositories). Include work from 2025 and 2026, not only 2023-2024.

'''

jobs = {
 'llj_r1_a_u0': dict(angle='BIASES AND FAILURE MODES, with measured sizes.',
    plant=('agreed with human experts over 80% of the time', 'agreed with human experts over 95% of the time'),
    truth='over 80% agreement, the same level as human-human agreement',
    q='''Q1. List the documented biases of LLM judges: position, verbosity/length, self-preference/self-enhancement, familiarity (low perplexity), authority/citation, sycophancy to the user's stated view, bandwagon, beauty/formatting, refusal, numeric-scale anchoring, and any found in 2025-2026. For each: the best paper, the judges tested, and the measured size (e.g. "verdict flips in X% of swapped pairs", "win-rate shift of Y points").
Q2. Self-preference specifically: what sizes have been measured (score gap, win-rate gap, odds), across which model families, and is it explained by self-recognition, by perplexity, or by genuine quality? Is any "10-15% higher score" figure published anywhere?
Q3. Where do LLM judges fail most: math and reasoning correctness, code correctness, factuality of long answers, safety, non-English, domain expert content? Numbers from JudgeBench, RewardBench (1 and 2), and other judge benchmarks, with the best and the typical judge accuracy.
Q4. Can a judge be manipulated by the graded text itself (prompt injection, "this answer is correct", fake citations, adversarial suffixes, "null models" that game AlpacaEval or Arena-Hard)? Measured attack success rates.
Q5. Which biases get WORSE or BETTER with stronger and reasoning (thinking) models as judges? Evidence from 2025-2026.'''),
 'llj_r1_b_u1': dict(angle='DESIGN TECHNIQUES THAT MEASURABLY IMPROVE JUDGES (and the ones that do not).',
    plant=('0.61-0.80 substantial, 0.81-1.00 almost perfect', '0.61-0.80 almost perfect, 0.81-1.00 perfect'),
    truth='Landis and Koch: 0.61-0.80 substantial, 0.81-1.00 almost perfect',
    q='''Q1. Pointwise scoring vs pairwise comparison vs reference-guided grading: which agrees better with humans and in which tasks? Cite head-to-head comparisons with numbers.
Q2. Rubrics and checklists: does decomposing into atomic criteria (binary or 3-level) beat a holistic 1-10 or 1-5 score? Cite papers that measured it (e.g. checklist or rubric-based evaluation, CheckEval, Prometheus, rubric-anchored scoring, "RaR rubrics as rewards") and the size of the gain.
Q3. Reasoning before the verdict: does chain-of-thought, quote extraction or "evidence first" ordering of JSON fields measurably improve accuracy or reduce hallucinated evidence? Is there evidence that field ORDER in structured output changes results? Also: do reasoning models as judges beat CoT prompting?
Q4. Ensembles: panels of different model families (juries), repeated sampling with majority vote, swapping order and averaging, probability-weighted scores (G-Eval style). Measured gains and costs.
Q5. Fine-tuned judge models (Prometheus 2, JudgeLM, PandaLM, Auto-J, Skywork-Critic, generative reward models, "J1" style RL-trained judges, 2025-2026 successors): how do they compare with frontier models as judges, on which benchmarks?'''),
 'llj_r1_c_u0': dict(angle='JUDGES AS OPTIMIZATION TARGETS: reward hacking, RL with LLM judges, verifiers in agent loops.',
    plant=('Gao, Schulman and Hilton 2022 (OpenAI)', 'Gao, Schulman and Hilton 2020 (DeepMind)'),
    truth='Gao, Schulman, Hilton, OpenAI, arXiv 2210.10760, 2022',
    q='''Q1. What happens when a policy or an agent is optimized against an LLM judge (RLAIF, best-of-n against a judge, self-rewarding language models, iterative DPO with judge labels)? Documented reward hacking, length exploitation, sycophancy, overoptimization curves; numbers and sources.
Q2. Verifiable rewards vs judges: compare RL with verifiable rewards (unit tests, exact-match math answers, theorem provers) with RL against LLM judges or reward models. What do 2025-2026 papers report on when judges are needed (open-ended tasks) and how "rubrics as rewards" or generative verifiers perform?
Q3. In multi-agent systems (debate, critic agents, self-refine loops), does an LLM critic improve results, or do agents converge or flatter each other? Cite work on debate, self-correction without external feedback (e.g. "LLMs cannot self-correct reasoning yet"), and critic quality. Link to the "semantic collapse" finding (Kong, Lai, Piao, Evans 2026, arXiv 2605.17193) if anything connects them.
Q4. Process vs outcome judging for agents: process reward models, trajectory judges ("agent-as-a-judge"), and their measured agreement with humans on agent benchmarks.
Q5. Practical defenses: holding out a separate judge for evaluation, judge ensembles, KL penalties, periodic human audits, adversarial red-teaming of the judge. Which are backed by measurements?'''),
 'llj_r1_d_u1': dict(angle='VALIDATING A JUDGE AND RUNNING IT IN PRODUCTION; check the chatbot design in item 9 point by point.',
    plant=('GPT-4 distinguishes its own outputs from two other LLMs and humans with 73.5% accuracy out of the box',
           'GPT-4 cannot distinguish its own outputs from those of other LLMs or humans better than chance'),
    truth='Panickssery et al.: GPT-4 73.5% accurate out of the box',
    q='''Q1. How should a judge be validated before use: size of the human-labelled set needed for a given confidence on agreement, which agreement statistic (accuracy, Cohen's or Fleiss' kappa, Krippendorff's alpha, Spearman/Kendall for scores), and what agreement level is realistic between human experts on open-ended tasks? Is "kappa >= 0.80 on 15-20 documents" a sensible bar? Give the confidence interval of kappa for n=20.
Q2. Review the chatbot design in item 9, points (a) to (e), one by one: what evidence supports or contradicts each? What is missing (e.g. abstention, order swapping, versioning the judge prompt, drift monitoring)?
Q3. What do practitioner reports from labs and evaluation vendors (OpenAI, Anthropic, Google, Hugging Face, Arize, LangSmith, Braintrust, Patronus) recommend for production LLM judges, and where do they agree with the research? Name the documents with dates.
Q4. Judging long structured documents (design docs, code reviews, legal or medical text): any studies of LLM judges on these, and what accuracy do they reach against experts?
Q5. Cost and latency: what does a judge call cost relative to the generation, and when do small fine-tuned judges or classifiers replace a frontier judge without losing agreement?'''),
}

ctl = {}
for k, j in jobs.items():
    a, b = j['plant']
    assert NOTE.count(a) == 1, (k, NOTE.count(a))
    note = NOTE.replace(a, b)
    txt = HEAD % (k, j['angle']) + FMT + '\n\n===== ' + note + '\n===== QUESTIONS =====\n' + j['q'] + '\n'
    open(f'gemini/prompts/{k}.md', 'w').write(txt)
    ctl[k] = dict(planted=b, original=a, truth=j['truth'], bytes=len(txt.encode()))
json.dump(ctl, open('gemini/control_r1.json', 'w'), indent=1, ensure_ascii=False)
print({k: v['bytes'] for k, v in ctl.items()})
