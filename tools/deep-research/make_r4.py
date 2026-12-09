"""Round 4: attack my draft guidance (draft.md) against sheet v3 (facts.json). One planted false statement per send.
python3 tools/make_r4.py"""
import json

F = json.load(open('facts.json'))
DRAFT = open('draft.md').read()
SHEET = '\n'.join(f"{r[0]}\t{r[1]}\t{r[2]}\t{r[3]}" for r in F['biases'] + F['techniques'])

PLANTS = {
 'llj_r4_m_u0': ('kappa 0.80 at n=20 has a 95% interval of about [0.49, 1.00]', 'kappa 0.80 at n=20 has a 95% interval of about [0.76, 0.84]'),
 'llj_r4_n_u1': ('(about 90% vs 70% on DevAI), at about 10x the time', '(about 90% vs 70% on DevAI), at the same time and cost'),
 'llj_r4_o_u0': ('there is no fixed 10-15% figure', 'the measured figure is a fixed 10-15% boost'),
 'llj_r4_p_u1': ('cut-off of 0.90 with MiniLM caught 0 of 6 paraphrases', 'cut-off of 0.90 with MiniLM caught 6 of 6 paraphrases'),
}
ANGLES = {
 'llj_r4_m_u0': ('ATTACK THE CONCLUSIONS (C1-C6) AND THE DECISION GUIDE (D1-D7). Which statements overreach the cited rows, contradict them, or miss a stronger result?',
  '''Q1. For each of C1-C6 and D1-D7: supported by its cited rows as worded? If not, the corrected wording.
Q2. Which decision in D1-D7 would you change for a team with a small budget (no human experts available)? What is the cheapest defensible alternative?
Q3. One missing conclusion that a practitioner most needs, with its source.'''),
 'llj_r4_n_u1': ('ATTACK THE AGENT-LOOP DESIGN (L1-L7) AND MONITORING (M1-M4). Look for steps that would fail in practice or that the cited rows do not support.',
  '''Q1. For each of L1-L7 and M1-M4: supported, partly supported, or unsupported? Corrected wording where needed.
Q2. Where would this loop still be gamed? Describe the most likely exploit and the cheapest check that catches it.
Q3. Is "cap revisions at 3" defensible? Any measurement of revision-count effects in self-refine or critic loops (with numbers)?'''),
 'llj_r4_o_u0': ('ATTACK THE CORRECTED HYBRID VERIFIER (H1-H6) AND THE UNKNOWNS (U1-U3).',
  '''Q1. For each of H1-H6: is the correction right and sufficient? What is still missing to make the verifier trustworthy for design-document review?
Q2. Has anything been published on LLM judges for software architecture or design-document review (2024-2026)? Authors, ids, numbers. Write "not found" if none.
Q3. Is U1-U3 still unknown as of December 2026? Cite anything that answers them.'''),
 'llj_r4_p_u1': ('CONSISTENCY AUDIT. Check every sentence of the DRAFT against SHEET v3: list each sentence whose number, direction or scope does not match the row it cites, and each claim that cites no row and is not marked judgment.',
  '''Q1. List every mismatch between DRAFT and SHEET v3 (sentence id, what the draft says, what the row says).
Q2. List every claim in DRAFT with no row and no "judgment" label.
Q3. Which three sentences would a skeptical reviewer attack first, and why?'''),
}
FMT = '''Reply format, strictly:
PART 1. ONE fenced code block holding a tab-separated table, one row per DRAFT sentence id (C1..U3) that is WRONG, OVERSTATED or UNSUPPORTED (skip sentences you accept), most serious first, at most 12 rows:
id<TAB>what is wrong<TAB>the sentence as it should read<TAB>source or SHEET row<TAB>confidence (sure/likely/guess)
PART 2. Answer the QUESTIONS in order. New findings need "Source:" with authors, title, arXiv id or venue, year, URL, marked [opened] or [memory]. Write "not found" rather than guess.
PART 3. Five lines at most.
No praise. Keep the reply under 1,800 words.'''
HEAD = '''JOB %s. Today is 9 December 2026. Final review round. Below are a fact sheet on LLM-as-a-judge (every row checked against its paper after three review rounds) and DRAFT guidance written from it. Your job: %s
Use search and open primary pages where you need new evidence.

'''
ctl = {}
for k, (angle, q) in ANGLES.items():
    a, b = PLANTS[k]
    assert DRAFT.count(a) == 1, k
    txt = (HEAD % (k, angle) + FMT + '\n\n===== SHEET v3 (id, finding, authors, arXiv ids)\n' + SHEET +
           '\n\n===== DRAFT\n' + DRAFT.replace(a, b) + '\n===== QUESTIONS =====\n' + q + '\n')
    open(f'gemini/prompts/{k}.md', 'w').write(txt)
    ctl[k] = dict(planted=b, original=a, bytes=len(txt.encode()))
json.dump(ctl, open('gemini/control_r4.json', 'w'), indent=1, ensure_ascii=False)
print({k: v['bytes'] for k, v in ctl.items()})
