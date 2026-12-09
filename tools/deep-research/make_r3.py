"""Round 3: fact sheet v2 (corrected, all rows checked at arXiv) + my rulings on reviewer disputes.
Two sends attack it, two write design syntheses from it. One planted false row per send.
python3 tools/make_r3.py"""
import json

F = json.load(open('facts.json'))
ROWS = F['biases'] + F['techniques']

PLANTS = {
 'llj_r3_i_u0': ('A10', 'GPT-4o 50.9-56.6% vs 50% chance', 'GPT-4o 70.9-76.6% vs 50% chance'),
 'llj_r3_j_u1': ('B10', 'Proxy reward rises while gold reward rises then falls', 'Proxy reward rises while gold reward stays flat from the start'),
 'llj_r3_k_u0': ('A13', 'pairwise verdicts flipped about 35% vs about 9% for pointwise scores', 'pairwise verdicts flipped about 9% vs about 35% for pointwise scores'),
 'llj_r3_l_u1': ('B13', 'about 90% expert agreement vs about 70% for a plain LLM judge', 'about 70% expert agreement vs about 90% for a plain LLM judge'),
}

ANGLES = {
 'llj_r3_i_u0': ('ATTACK MY RULINGS AND SHEET v2. Below are the corrected sheet and my rulings on four disputes raised by earlier reviewers. Find what is still wrong. Check each ruling against the paper text.',
  '''Q1. For each of my four RULINGS: correct or not? Quote the paper sentence or table cell that decides it.
Q2. Which rows of SHEET v2 are still wrong, misleading or out of date? Strongest source for each.
Q3. Which single row, if wrong, would most change a practitioner's design? Why.'''),
 'llj_r3_j_u1': ('FIND THE OPPOSITE. For each design lesson implied by SHEET v2, look hard for published results showing the opposite or showing the lesson does not transfer (other tasks, newer models, long documents, agents).',
  '''Q1. Implied lessons: (1) use pointwise rubric scoring over pairwise; (2) swap order when pairwise; (3) checklists over holistic scores; (4) small k sampling helps; (5) cross-family juries; (6) reasoning judges for objective correctness; (7) make the judge solve or commit first; (8) strip prior scores and revision metadata; (9) escalate uncertain items to humans; (10) validate with 50-100 items per class. For each: the strongest opposite or limiting result with numbers, or "none found".
Q2. Which lesson has the weakest evidence for judging long open-ended documents (design docs, research briefs)?
Q3. What experiment would settle the weakest one, with sample sizes?'''),
 'llj_r3_k_u0': ('DESIGN SYNTHESIS: a decision guide for practitioners. Use ONLY rows of SHEET v2 you accept (cite ids); mark anything else "judgment".',
  '''Q1. Decision table: for each situation give the evaluation method and why (row ids): (a) output checkable by code or tests; (b) objective answer but hard to check (math proof, factual claim); (c) open-ended document quality; (d) comparing two system versions; (e) agent trajectories; (f) safety screening; (g) a judge used as an RL reward or as the stop rule of an agent loop.
Q2. Rewrite this chatbot design so it is supported by SHEET v2: "deterministic hard gates first; final score = indicator(gates passed) x (0.3 soft-rule score + 0.7 judge score); judge from a different model family because same-family judges score 10-15% higher; atomic PASS/PARTIAL/FAIL checklist; JSON fields quotes -> reasoning -> verdict; calibrate on 15-20 documents with kappa >= 0.80". Give the corrected design point by point with row ids.
Q3. The three most common mistakes teams make with LLM judges, each with the row that shows the cost.'''),
 'llj_r3_l_u1': ('JUDGES INSIDE AGENT LOOPS. A team runs multi-agent loops (generator, critic, judge) that revise documents and code until a judge accepts. Using SHEET v2 (cite ids) and the semantic-collapse result (closed multi-LLM loops narrow semantically; arXiv 2605.17193), say how to use judges there without reward hacking or collapse.',
  '''Q1. What fails when the same or similar models generate, criticize and judge in a closed loop? Cite rows and any other published measurements.
Q2. Concrete loop design: what the judge sees and does not see, what feedback goes back to the generator, how many revisions, when to stop, what to log, where humans enter. Row ids for each choice.
Q3. Monitoring: which signals show the loop is gaming the judge or collapsing (e.g. judge-pass rising while held-out checks fall, rising similarity between revisions)? Give thresholds only if a source supports them, otherwise mark "judgment".'''),
}

FMT = '''Reply format, strictly:
PART 1. ONE fenced code block holding a tab-separated table, one row per row id of SHEET v2 that you think is WRONG, MISLEADING or OUT OF DATE (skip rows you accept), most serious first, at most 10 rows:
row<TAB>what is wrong<TAB>the row as it should read<TAB>source (authors, title, arXiv id, URL)<TAB>confidence (sure/likely/guess)
PART 2. Answer the QUESTIONS in order. Every finding and number needs "Source:" with authors, title, arXiv id or venue, year, URL, marked [opened] or [memory]. Write "not found" rather than guess.
PART 3. Five lines at most.
No praise. Keep the reply under 1,800 words.'''

HEAD = '''JOB %s. Today is 9 December 2026. Third review round of a fact sheet on LLM-as-a-judge. Every row was checked against the arXiv paper by its author after two earlier review rounds. Your job: %s
Use search and open primary pages.

'''

RULINGS = '\n'.join(f"RULING {r[0]}: dispute: {r[1]}. My ruling: {r[2]}." for r in F['reviewer_errors'])


def sheet(plant):
    out = []
    for rid, txt, auth, ids, where in ROWS:
        if rid == plant[0]:
            assert txt.count(plant[1]) == 1, plant
            txt = txt.replace(plant[1], plant[2])
        out.append(f"{rid}\t{txt}\t{auth}\t{ids}")
    return '\n'.join(out)


ctl = {}
for k, (angle, q) in ANGLES.items():
    p = PLANTS[k]
    body = '===== SHEET v2 (id, finding, authors, arXiv ids)\n' + sheet(p)
    if k == 'llj_r3_i_u0':
        body += '\n\n===== MY RULINGS ON EARLIER DISPUTES\n' + RULINGS
    txt = HEAD % (k, angle) + FMT + '\n\n' + body + '\n\n===== QUESTIONS =====\n' + q + '\n'
    open(f'gemini/prompts/{k}.md', 'w').write(txt)
    ctl[k] = dict(row=p[0], planted=p[2], original=p[1], bytes=len(txt.encode()))
json.dump(ctl, open('gemini/control_r3.json', 'w'), indent=1, ensure_ascii=False)
print({k: v['bytes'] for k, v in ctl.items()})
