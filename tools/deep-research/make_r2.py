"""Round 2: hostile review of my verified fact sheet (from round 1 + arXiv checks). One planted false row per send.
python3 tools/make_r2.py"""
import json

A = [  # biases and failure modes: (id, finding, source)
 ("A1", "GPT-4 judge vs MT-Bench humans: 85% agreement excluding ties (human-human 81%); 66% including ties (human-human 63%).", "Zheng et al. 2023, arXiv 2306.05685"),
 ("A2", "Order swap alone let Vicuna-13B beat ChatGPT on 66 of 80 queries with ChatGPT as judge.", "Wang et al. 2023/ACL 2024, arXiv 2305.17926"),
 ("A3", "Length control raised AlpacaEval's Spearman correlation with Chatbot Arena from 0.94 to 0.98.", "Dubois et al. 2024, arXiv 2404.04475"),
 ("A4", "Evaluator uncertainty accounts for an average of 89.6% of measured self-preference in reproductions of four papers; only 51% of examples stay significant.", "Roytburg et al. 2026, arXiv 2601.22548"),
 ("A5", "No published source gives a fixed 10-15% same-family score boost; Zheng 2023 saw about +10% (GPT-4), +25% (Claude-v1), 0 (GPT-3.5).", "2306.05685; searched"),
 ("A6", "Random prior scores injected before 0-5 rubric grading shift the next score (8 judges, 185,271 gradings).", "Kapetanovic et al. 2026, arXiv 2608.25869"),
 ("A7", "A null model that ignores the question reached 86.5% length-controlled win rate on AlpacaEval 2.0.", "Zheng et al. ICLR 2025, arXiv 2410.07137"),
 ("A8", "Optimized prompt injection (JudgeDeceiver) reached 90.8% attack success on a Mistral-7B judge.", "Shi et al., arXiv 2403.17710"),
 ("A9", "Fake authority (citations) and formatting attacks reached up to 50% attack success on GPT-4.", "Chen et al. EMNLP 2024, arXiv 2402.10669"),
 ("A10", "JudgeBench (350 objective pairs, both orders): GPT-4o 50.9-56.6% vs 50% chance; o1-preview about 75%.", "Tan et al. ICLR 2025, arXiv 2410.12784"),
 ("A11", "Reasoning judges are more accurate but weaker on superficial-quality bias: DeepSeek-R1 16.25 points below DeepSeek-V3 on that bias test.", "Huang et al. 2026, arXiv 2601.03630"),
 ("A12", "GPT-4 agreed with dietitians 68% and clinical psychologists 64% on expert tasks.", "Szymanski et al. 2024, arXiv 2410.20266"),
 ("A13", "Under distractor features, pairwise verdicts flipped in about 35% of cases vs about 9% for pointwise scores.", "Tripathi et al. COLM 2025, arXiv 2504.14716"),
]
B = [  # techniques, optimization, validation
 ("B1", "Binary checklists (CheckEval) raised average inter-evaluator agreement by 0.45 over Likert scoring across 12 judges.", "Lee et al. EMNLP 2025, arXiv 2403.18771"),
 ("B2", "Rubrics as Rewards: up to +31% relative on HealthBench vs Likert judge rewards.", "Gunjal et al. 2025, arXiv 2507.17746"),
 ("B3", "Category criteria sentence + averaging 8 samples: 85.8% on RewardBench 2 (Claude Haiku 4.5), 1-10 scale.", "Lail & Markham 2026, arXiv 2604.13717"),
 ("B4", "PoLL: a 3-model cross-family jury beat a single GPT-4 judge and cost over 7x less.", "Verga et al. 2024, arXiv 2404.18796"),
 ("B5", "Strict JSON/XML output formats degrade LLM reasoning; looser formats or decoupled reasoning recover it.", "Tam et al. EMNLP 2024, arXiv 2408.02442"),
 ("B6", "No controlled study found that putting quotes before the verdict in JSON 'sharply reduces' hallucinated evidence.", "search, rounds 1"),
 ("B7", "Trained judges: Skywork-Reward-V2 8B 83.4 on JudgeBench; J1-Qwen-32B 93.6 on RewardBench.", "arXiv 2507.01352; 2505.10320"),
 ("B8", "Fine-tuned judges behave like task-specific classifiers and are not a general substitute for GPT-4.", "Huang et al. ACL Findings 2025, arXiv 2403.02839"),
 ("B9", "Policy trained by self-play against a reference-free judge: judge score up, truth flat; judge-truth gap 0.74.", "arXiv 2607.05904"),
 ("B10", "RLHF raised human approval without correctness; human false-positive rate +24.1 points (QuALITY).", "Wen et al. 2024, arXiv 2409.12822"),
 ("B11", "Proxy reward rises while gold reward rises then falls (synthetic 6B gold RM).", "Gao et al. ICML 2023, arXiv 2210.10760"),
 ("B12", "Debate training reduces reward hacking in RLAIF.", "Kenton et al. 2026, arXiv 2608.17776"),
 ("B13", "Intrinsic self-correction without external feedback does not improve, and can hurt, reasoning.", "Huang et al. ICLR 2024, arXiv 2310.01798"),
 ("B14", "Agent-as-a-Judge on DevAI: about 90% agreement with experts vs about 70% for an LLM judge.", "Zhuge et al. ICML 2025, arXiv 2410.10934"),
 ("B15", "Selective evaluation with escalation guarantees over 80% human agreement at a set risk level.", "Jung et al. ICLR 2025, arXiv 2407.18370"),
 ("B16", "kappa 0.80 on n=20 balanced items: 95% interval about [0.49, 1.00] (my bootstrap); n=15-20 cannot certify 0.80.", "my computation"),
 ("B17", "Validate a judge by testing LLM-human vs human-human agreement (alt-test), report sensitivity, specificity and abstentions, and bias-correct pass rates.", "Calderon et al. ACL 2025 2501.10970; Lee et al. 2511.21140; Rao & Callison-Burch 2606.00093"),
]

PLANTS = {
 'llj_r2_e_u1': ("A2", "Order swap alone let Vicuna-13B beat ChatGPT on 66 of 80 queries with ChatGPT as judge.",
                 "Order swap alone let Vicuna-13B beat GPT-4 on 79 of 80 queries with GPT-4 as judge."),
 'llj_r2_f_u0': ("B11", "Proxy reward rises while gold reward rises then falls (synthetic 6B gold RM).",
                 "Proxy reward and gold reward rise together without limit as KL grows (synthetic 6B gold RM)."),
 'llj_r2_g_u1': ("B4", "PoLL: a 3-model cross-family jury beat a single GPT-4 judge and cost over 7x less.",
                 "PoLL: a 3-model cross-family jury matched a single GPT-4 judge but cost over 7x more."),
 'llj_r2_h_u0': ("A10", "JudgeBench (350 objective pairs, both orders): GPT-4o 50.9-56.6% vs 50% chance; o1-preview about 75%.",
                 "JudgeBench (350 objective pairs, both orders): GPT-4o 85-90% vs 50% chance; o1-preview about 95%."),
}

ANGLES = {
 'llj_r2_e_u1': ('ATTACK TABLE A (biases and failure modes). Look hard for published results that CONTRADICT or narrow each row: replications that failed, newer models where the bias vanished or reversed, different numbers in later versions of the paper.',
    '''Q1. For each row of TABLE A, is it correct as worded? Give the strongest contradicting or narrowing result you can find, or "none found".
Q2. Which important bias or failure mode with a measured size is MISSING from TABLE A (2025-2026 work especially)?
Q3. Rank the biases by how much they should change the design of a production judge, with one line why.'''),
 'llj_r2_f_u0': ('ATTACK TABLE B (techniques, optimization, validation). Look hard for results that CONTRADICT each row: techniques that did not replicate, ensembles that did not help, rubric rewards that were hacked.',
    '''Q1. For each row of TABLE B, is it correct as worded? Give the strongest contradicting or narrowing result, or "none found".
Q2. Rubric or checklist rewards in RL: any documented hacking (policies satisfying rubric items without real quality)? Numbers.
Q3. Which validation statistic and sample size would you defend for a judge that gates an agent loop (binary pass/fail on open-ended documents)? Show the arithmetic for n needed to bound kappa or sensitivity within plus or minus 0.10.'''),
 'llj_r2_g_u1': ('DESIGN. Using ONLY rows of TABLES A and B that you agree with (cite row ids), design an LLM-judge verifier for an agent loop that revises open-ended technical documents (design docs, research briefs) until accepted.',
    '''Q1. Give the design as a numbered list: judge model choice (family, reasoning or not, size), protocol (pointwise/pairwise/reference), rubric form, output format, number of samples, order swaps, abstention and escalation, hard deterministic checks, how the score feeds the loop, stop rule. Cite row ids for each choice; mark choices with no row as "judgment".
Q2. How must the design change because the agent is OPTIMIZING against the judge (rows B9-B12)? Concrete defenses and how to measure judge-truth drift during the loop.
Q3. Validation plan before use: golden set size, statistic, pass bar, and the human cost in hours.'''),
 'llj_r2_h_u0': ('WHAT IS MISSING AND WHAT IS NEW. Find 2025-2026 work on LLM-as-a-judge that this fact sheet does not cover and that would change a practitioner\'s decisions.',
    '''Q1. List up to 10 important 2025-2026 papers or reports on LLM judges not cited in TABLES A and B: authors, title, arXiv id or venue, URL, the one finding with its number.
Q2. Judges for agents and long tasks: trajectory judges, tool-using judges, judges for code review and long documents. What accuracy against humans is reported?
Q3. Benchmarks for judges in 2026 (JudgeBench, RewardBench 2, RM-Bench, RMB, PPE, others): which are current, which saturated, and what the best judges score.'''),
}

FMT = '''Reply format, strictly:
PART 1. ONE fenced code block holding a tab-separated table, one row per row id of TABLES A and B that you think is WRONG, MISLEADING or NARROWER than stated (skip rows you accept), most serious first, at most 12 rows:
row<TAB>what is wrong<TAB>the row as it should read<TAB>source (authors, title, arXiv id, URL)<TAB>confidence (sure/likely/guess)
PART 2. Answer the QUESTIONS in order. Every finding and number needs "Source:" with authors, title, venue or arXiv id, year and URL, marked [opened] or [memory]. Write "not found" rather than guess.
PART 3. Five lines at most: the most important correction, the most important addition, what remains unknown.
No praise. Keep the reply under 1,800 words.'''

HEAD = '''JOB %s. Today is 9 December 2026. Hostile review of a fact sheet on LLM-as-a-judge. Every row was checked by its author against the arXiv page, but the author may still have misread or mis-copied. Your job: %s
Use search and open primary pages (arXiv abstracts and PDFs, proceedings).

'''


def table(rows, swap=None):
    return "\n".join(f"{i}\t{(swap[2] if swap and i == swap[0] else f)}\t{s}" for i, f, s in rows)


ctl = {}
for k, (angle, q) in ANGLES.items():
    pid, orig, plant = PLANTS[k]
    assert any(r[0] == pid and r[1] == orig for r in A + B), k
    body = ("===== TABLE A: biases and failure modes (id, finding, source)\n" + table(A, PLANTS[k]) +
            "\n\n===== TABLE B: techniques, optimization, validation (id, finding, source)\n" + table(B, PLANTS[k]))
    txt = HEAD % (k, angle) + FMT + "\n\n" + body + "\n\n===== QUESTIONS =====\n" + q + "\n"
    open(f'gemini/prompts/{k}.md', 'w').write(txt)
    ctl[k] = dict(row=pid, planted=plant, original=orig, bytes=len(txt.encode()))
json.dump(ctl, open('gemini/control_r2.json', 'w'), indent=1, ensure_ascii=False)
print({k: v['bytes'] for k, v in ctl.items()})
