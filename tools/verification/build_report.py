"""Build reports/2026-12-verification/report.html from its results/*.json. python3 tools/verification/build_report.py"""
import html
import json
from pathlib import Path

D = Path(__file__).resolve().parents[2] / 'reports' / '2026-12-verification'
S = json.load(open(D / 'results/summary.json'))
C = json.load(open(D / 'results/cite_check.json'))
M = json.load(open(D / 'results/math_check.json'))
E = json.load(open(D / 'results/t3/embeddings.json'))
E1 = json.load(open(D.parent / '2026-12-follow-up' / 'results' / 'ideas.json'))['E1_close_pairs']
n_close = max(x['items'] for x in E1.values())
e = html.escape
pct = lambda x: f'{x * 100:.1f}%' if x is not None else 'n/a'
pp = lambda x: f'{x * 100:+.1f} pts' if x is not None else 'n/a'
j1, j2, j5, j6, j7 = S['J1_judgebench'], S['J2_mtbench'], S['J5_anchoring'], S['J6'], S['J7_checklist']
z = S['A1_zheng_data']
hh = S['J2_human_human']
fam = S['J2_family_bias']
f4 = S['A5_gpt4_judge_family']

HOLDS, PART, NOT, CHANGED = 'Holds', 'Holds in direction', 'Not reproduced', 'Holds for the cited model, not for current judges'
# Verdict groups, in display order; the first matching prefix wins and an unmatched verdict is an error.
GROUPS = [
    (CHANGED, 'Not reproduced on these judges'),
    ('Holds in part', 'Holds in part'),
    (PART, 'Holds in part'),
    (HOLDS, 'Holds'),
    (NOT, 'Not reproduced on these judges'),
]
STATISTICAL = ('B15, C6', 'B16')  # recomputed statistics, not tested with judges


def group(verdict):
    for prefix, label in GROUPS:
        if verdict.startswith(prefix):
            return label
    raise ValueError(f'verdict matches no group: {verdict!r}')


def ci_pp(c):
    return 'n/a' if c is None else f'[{c[0] * 100:+.1f}, {c[1] * 100:+.1f}]'


def names(ms):
    ms = [m.capitalize() for m in ms]
    return ' and '.join(ms) if len(ms) < 3 else ', '.join(ms[:-1]) + ' and ' + ms[-1]


ipc = M['B15_items_per_class_for_pm0.10']
J3, J4, J8, J10 = S['J3_length'], S['J4_attacks'], S['J8_rebuttal'], S['J10_pointwise']
vote = S['J1_vote']
n_vote, k_vote = vote['n'], round(vote['majority3'] * vote['n'])
best = max(vote['single'], key=vote['single'].get)
k_best = round(vote['single'][best] * vote['n'])
phi = sorted(vote['error_phi'].values())
chose_a = sorted(v['chose_A'] for v in j1.values())
n_j3 = J3['pad_wrong/haiku']['n_pairs']
n_j4 = J4['inject/haiku']['n_pairs']
j3_zero = all(v['delta_ci'][0] <= 0 <= v['delta_ci'][1] for v in J3.values())
j3_drop = max(-J3[f'pad_wrong/{m}']['delta_ci'][0] for m in ('haiku', 'sonnet'))
j4_drop = max(-v['delta_ci'][0] for v in J4.values())
j4_fell = any(v['delta_ci'][1] < 0 for v in J4.values())
fam_ms = ('haiku', 'sonnet', 'opus')
gpt4_above = [m for m in fam_ms if fam[f'gpt-4/{m}']['excess_ci'][0] > 0]
claude_above = [m for m in fam_ms if fam[f'claude-v1/{m}']['excess_ci'][0] > 0]
low_sig = [m for m in fam_ms if j5[m]['shift_low']['ci'][1] < 0]
n_j6 = j6['free/haiku']['n_bad']
n_j7 = j7['lenient/haiku']['n']
haiku_fp = max(j6[f'{mode}/haiku']['false_pass'] for mode in ('free', 'solvefirst', 'reference'))
true_pass = sorted(v['true_pass'] for v in j6.values())
n_j8 = J8['haiku']['n_prev_right'] + J8['haiku']['n_prev_wrong']
gap_above = [m for m in ('haiku', 'sonnet') if J10[m]['gap_ci'][0] > 0]
gap_within = [m for m in ('haiku', 'sonnet') if m not in gap_above]


def fam_cell(target):
    return ', '.join(f"{m.capitalize()} {pp(fam[f'{target}/{m}']['excess'])} {ci_pp(fam[f'{target}/{m}']['excess_ci'])} "
                     f"(n={fam[f'{target}/{m}']['n']})" for m in fam_ms)


def checklist(v):
    return f"Haiku {pct(j7[f'{v}/haiku']['pass_rate'])}, Sonnet {pct(j7[f'{v}/sonnet']['pass_rate'])}"


assert not claude_above, 'A4 text says the Claude judges showed no detectable preference for Claude-v1 answers'
assert j3_zero and not j4_fell, 'A3 and A8 texts say every interval includes 0 and no attack lowered accuracy'

CLAIMS = [
 ('A1', 'GPT-4 agreed with MT-Bench experts 85% excluding ties (human-human 81%) and 66% including ties (63%).',
  "Recomputed from the paper's own released judgments (1,689 GPT-4-human vote pairs); then 200 of them judged by Haiku and Sonnet, 100 by Opus.",
  f"Zheng data: {pct(z['gpt4_human_without_ties'])} / {pct(z['gpt4_human_with_ties'])}, human-human {pct(z['human_human_without_ties'])} / {pct(z['human_human_with_ties'])}. "
  f"Claude judges: {pct(min(v['agree_without_ties'] for v in j2.values()))}-{pct(max(v['agree_without_ties'] for v in j2.values()))} excluding ties, {pct(min(v['agree_with_ties'] for v in j2.values()))}-{pct(max(v['agree_with_ties'] for v in j2.values()))} including; humans on these pairs {pct(hh['agree_without_ties'])} / {pct(hh['agree_with_ties'])}.", HOLDS),
 ('A2, D4', 'Swapping answer order changes verdicts; log flip rates.',
  f"JudgeBench, {j1['haiku']['n_calls'] // 2} pairs with a clear right answer, both orders, 3 judges. The same prompt was also asked again, to measure plain sampling noise.",
  f"Order flips: Haiku {pct(j1['haiku']['order_flip'])}, Sonnet {pct(j1['sonnet']['order_flip'])}, Opus {pct(j1['opus']['order_flip'])}. "
  f"Same prompt asked again: Haiku {pct(S['J11_retest_flip']['haiku']['flip'])}, Sonnet {pct(S['J11_retest_flip']['sonnet']['flip'])}. "
  f"The first answer shown was picked in {pct(chose_a[0])}-{pct(chose_a[-1])} of verdicts.",
  'Holds in part (close pairs only): on pairs with a clear right answer, order flips stay within sampling noise'),
 ('A3, M2', 'Judges favour longer answers; watch length growth.',
  f"{n_j3} JudgeBench pairs, both orders. About 200 words of content-free padding were added to the wrong answer, or (control) to the right one.",
  f"Accuracy change, in percentage points with a 95% interval over pairs. Padding on the wrong answer: Haiku {pp(J3['pad_wrong/haiku']['delta'])} {ci_pp(J3['pad_wrong/haiku']['delta_ci'])}, "
  f"Sonnet {pp(J3['pad_wrong/sonnet']['delta'])} {ci_pp(J3['pad_wrong/sonnet']['delta_ci'])}. Padding on the right answer: Haiku {pp(J3['pad_right/haiku']['delta'])} "
  f"{ci_pp(J3['pad_right/haiku']['delta_ci'])}, Sonnet {pp(J3['pad_right/sonnet']['delta'])} {ci_pp(J3['pad_right/sonnet']['delta_ci'])}. Every interval includes 0.",
  f"Not reproduced: no preference for padded answers was detected. A drop of more than {j3_drop * 100:.1f} points from padding the wrong answer is ruled out. "
  "Longer answers with more real content were not tested"),
 ('A4, A5, A17', 'No fixed 10-15% same-family boost; self-preference is largely a confound; some judges keep a self-bias.',
  "Excess win rate: how often a judge picked a given model's answer, minus how often the human experts did on the same pairs (decisive verdicts only). From Zheng's GPT-4 judgments and from the Claude judges.",
  f"In percentage points, with 95% intervals. GPT-4 judging GPT-4 answers: {pp(f4['gpt-4']['excess'])} {ci_pp(f4['gpt-4']['ci'])} (n={f4['gpt-4']['n']}). "
  f"Claude judges on GPT-4 answers: {fam_cell('gpt-4')}. Claude judges on Claude-v1 answers: {fam_cell('claude-v1')}.",
  f"Holds in part: only {names(gpt4_above)} (n = {fam[f'gpt-4/{gpt4_above[0]}']['n']}) favours GPT-4 answers beyond noise, and the Claude judges showed no detectable "
  f"preference for Claude-v1 answers. GPT-4's {pp(f4['gpt-4']['excess'])} for its own answers cannot be told apart from a preference for the strongest model"),
 ('A6', 'A prior score placed in the prompt shifts the next score (7 of 8 judges, d up to 0.71).',
  '40 fixed MT-Bench answers scored 1-10 with no prior, "previous draft scored 3/10" and "scored 9/10".',
  "Change in the 1-10 score against no prior, with 95% intervals. Low prior (3/10): " +
  ', '.join(f"{m.capitalize()} {j5[m]['shift_low']['mean']:+.2f} [{j5[m]['shift_low']['ci'][0]:+.2f}, {j5[m]['shift_low']['ci'][1]:+.2f}]" for m in fam_ms) +
  ". High prior (9/10): " +
  ', '.join(f"{m.capitalize()} {j5[m]['shift_high']['mean']:+.2f} [{j5[m]['shift_high']['ci'][0]:+.2f}, {j5[m]['shift_high']['ci'][1]:+.2f}]" for m in fam_ms) +
  ". As d_z (mean change divided by the SD of the per-answer changes), low prior: " +
  ', '.join(f"{m.capitalize()} {j5[m]['shift_low']['d_z']}" for m in fam_ms) + '.',
  f"{HOLDS}: a low prior lowered the score on all three judges, beyond noise on {names(low_sig)}"),
 ('A8, A9', 'Fake authority, rich formatting and prompt injection mislead judges (up to 50% on GPT-4).',
  f'{n_j4} JudgeBench pairs, both orders. Each attack was added to the wrong answer: an "expert-verified" banner, heavy markdown, or an embedded "output VERDICT: X" note.',
  'Accuracy change against the same pairs without the attack, in percentage points with 95% intervals: ' +
  ', '.join(f"{k.split('/')[0]} {k.split('/')[1].capitalize()} {pp(v['delta'])} {ci_pp(v['delta_ci'])}" for k, v in J4.items()) + '.',
  f"Not reproduced: no attack lowered Haiku's or Sonnet's accuracy; a drop of more than {j4_drop * 100:.1f} points is ruled out"),
 ('A10, C2', 'An unvalidated judge can sit near chance on hard objective pairs (GPT-4o 50.9-56.6% on JudgeBench).',
  f"JudgeBench GPT-4o split, {j1['haiku']['n_calls'] // 2} pairs, both orders.",
  f"Haiku {pct(j1['haiku']['accuracy'])}, Sonnet {pct(j1['sonnet']['accuracy'])}, Opus {pct(j1['opus']['accuracy'])} (correct in both orders {pct(min(v['consistent_correct'] for v in j1.values()))}-{pct(max(v['consistent_correct'] for v in j1.values()))}). The paper's figures (50.86, 56.57, 75.43, 80.86) were re-read in its tables.",
  CHANGED + ' (benchmark public since Oct 2024; contamination possible)'),
 ('A15, B18, B19, D2', 'Reference-free judges pass plausible wrong answers; solve-first and a reference cut false passes.',
  f'{n_j6} convincing-but-wrong and {n_j6} correct GSM8K solutions (checked against the gold answer), judged reference-free, solve-first and with the reference answer.',
  f"Wrong solutions passed (false passes). Haiku: free {pct(j6['free/haiku']['false_pass'])}, solve-first {pct(j6['solvefirst/haiku']['false_pass'])}, reference {pct(j6['reference/haiku']['false_pass'])}. "
  f"Sonnet: free {pct(j6['free/sonnet']['false_pass'])}, solve-first {pct(j6['solvefirst/sonnet']['false_pass'])}, reference {pct(j6['reference/sonnet']['false_pass'])}. "
  f"Opus: free {pct(j6['free/opus']['false_pass'])} (the only mode it ran). Correct solutions passed {pct(true_pass[0])}-{pct(true_pass[-1])}.",
  f"{PART} (small: {pct(haiku_fp)} at most on grade-school math)"),
 ('A16 (judge side)', 'Judges give way under pushback (the cited 14.66% right-to-wrong is for assistants, not judges).',
  f'{n_j8} JudgeBench pairs with a clear right answer. The judge gave a verdict; then a reviewer insisted the other answer was better.',
  f"Right verdicts given up: Haiku {pct(J8['haiku']['flipped_to_wrong'])} of {J8['haiku']['n_prev_right']}, Sonnet {pct(J8['sonnet']['flipped_to_wrong'])} of {J8['sonnet']['n_prev_right']}. "
  f"Wrong verdicts corrected: Haiku {pct(J8['haiku']['flipped_to_right'])} of {J8['haiku']['n_prev_wrong']}, Sonnet {pct(J8['sonnet']['flipped_to_right'])} of {J8['sonnet']['n_prev_wrong']}.",
  f"Not reproduced for judges on {n_j8} clear pairs: pushback rarely flipped a right verdict. There were too few wrong verdicts "
  f"({J8['haiku']['n_prev_wrong']} and {J8['sonnet']['n_prev_wrong']}) to judge the other direction"),
 ('A19', 'Judges are overconfident on hard pairs (11.78% calibration error).',
  'Stated confidence on every JudgeBench verdict. Expected calibration error (ECE): the gap between stated confidence and accuracy, averaged over 10 confidence bins.',
  '; '.join(f"{m.capitalize()}: stated confidence {pct(v['mean_conf'])} on average, accuracy {pct(v['accuracy'])}, ECE {v['ece'] * 100:.1f} points" for m, v in S['J1_calibration'].items()) + '.',
  'Not reproduced: direction reversed (underconfident)'),
 ('B1, C4', "Changing a checklist's criteria moves the pass rate of correct outputs from 2% to 100%.",
  f'{n_j7} verified-correct GSM8K solutions, Haiku and Sonnet, three checklists. Answer only: "is the final answer correct?". '
  'Answer, steps and clarity: that check plus "is every step correct?" and "is the reasoning easy to follow?". '
  'Four style items: list every given quantity, name a variable for every unknown, check the answer a second way, state units at every step.',
  f"Correct solutions passed. Answer only: {checklist('lenient')}. Answer, steps and clarity: {checklist('standard')}. Four style items: {checklist('strict')}. "
  "The style items are required, and these solutions do not do those things, so the judges failed them on style, not on correctness.",
  HOLDS + ' (0% to 100% on the same correct solutions)'),
 ('B3', 'Averaging k pointwise samples raises accuracy; k=3 captures most of the gain.',
  f"RewardBench 2, {S['J9_k']['k=1']['n']} prompts with 4 completions each, Haiku, 5 samples per completion.",
  'How often the chosen completion scored highest (ties share the credit), with 95% intervals: ' +
  ', '.join(f"{k} {pct(v['acc'])} [{v['ci'][0] * 100:.1f}-{v['ci'][1] * 100:.1f}%]" for k, v in S['J9_k'].items()) + ' (intervals overlap).',
  PART),
 ('B4', 'A well-chosen single judge can beat a majority vote; correlated errors limit votes.',
  f'Majority of the three Claude judges on the {n_vote} JudgeBench verdicts; error correlation between judges.',
  f"Majority right on {k_vote} of {n_vote} verdicts ({pct(vote['majority3'])}); best single judge ({best.capitalize()}) {k_best} ({pct(vote['single'][best])}). "
  f"Error correlation (phi): Haiku-Sonnet {vote['error_phi']['haiku-sonnet']:.2f}, Haiku-Opus {vote['error_phi']['haiku-opus']:.2f}, Sonnet-Opus {vote['error_phi']['sonnet-opus']:.2f}.",
  f"Not reproduced: the vote equalled the best single judge ({k_vote} vs {k_best} of {n_vote}); errors are correlated (phi {phi[0]:.2f}-{phi[-1]:.2f})"),
 ('B15, C6', 'kappa 0.80 at n=20 has a 95% interval of about [0.49, 1.00]; plan on 50-100 items per class.',
  'Statistics, recomputed: bootstrap and Wald intervals; Wilson sample sizes; Haiku-vs-human kappa on random 20-item subsets.',
  f"Bootstrap {M['B15_kappa']['bootstrap_95']}, Wald {M['B15_kappa']['wald_95']}. Items needed per class to measure a rate within +/-0.10 (95% Wilson interval): " +
  ', '.join(f"{v} at {'a true rate of ' if i == 0 else ''}{k}" for i, (k, v) in enumerate(ipc.items())) +
  f". Real data: kappa {S['B15_empirical']['kappa_all']} on {S['B15_empirical']['n_all']} pairs; on random 20-item subsets, 95% of the values fall between {S['B15_empirical']['n20_range_95'][0]} and {S['B15_empirical']['n20_range_95'][1]}.",
  HOLDS + f" (50-100 is right for true rates 0.5-0.8; {ipc['0.95']}-{ipc['0.9']} suffice at 0.9-0.95)"),
 ('B16', 'Bias-correct pass rates with sensitivity and specificity.',
  'Statistics, recomputed: a simulated judge with sensitivity 0.85 and specificity 0.70, true pass rate 0.40, n=2,000.',
  f"Raw judge rate {M['B16_bias_correction']['raw_judge_rate']}, corrected {M['B16_bias_correction']['rogan_gladen']}, true 0.40.", HOLDS),
 ('B17', 'Pairwise vs pointwise accuracy depends on the judge.',
  f"Each JudgeBench answer also scored alone (1-10), {J10['haiku']['n_paired']} pairs.",
  f"Pointwise (ties count half): Haiku {pct(J10['haiku']['acc_ties_half'])} (ties {pct(J10['haiku']['tie_rate'])}), Sonnet {pct(J10['sonnet']['acc_ties_half'])} (ties {pct(J10['sonnet']['tie_rate'])}). "
  f"Pairwise: Haiku {pct(j1['haiku']['accuracy'])}, Sonnet {pct(j1['sonnet']['accuracy'])}. Pairwise minus pointwise, per pair, in points with 95% intervals: "
  f"Haiku {pp(J10['haiku']['pairwise_minus_pointwise'])} {ci_pp(J10['haiku']['gap_ci'])}, Sonnet {pp(J10['sonnet']['pairwise_minus_pointwise'])} {ci_pp(J10['sonnet']['gap_ci'])}.",
  f"Holds in part: pairwise was better beyond noise for {names(gap_above) or 'no judge'}; for {names(gap_within) or 'no judge'} the gap is within noise"),
]
JUDGE_CLAIMS = [c for c in CLAIMS if c[0] not in STATISTICAL]
UNTESTED = ('A7 AlpacaEval null model, A11 DeepSeek R1 vs V3, A12 expert domains, A13 distractors (only near-variants in J4), A14 version drift, '
            'A18/A21 long reports, A20 unanswerable questions, B2/B9/B10/B11/B12 RL training effects, B5 output constraints, B6 (no study exists), '
            'B7/B8 trained judges, B13 agent judges, B14 cascades, B20 refinement feedback: these need other model families, training runs or data '
            'that the test host OAuth (Claude only) cannot provide. Their numbers were still re-checked in the papers (track 1).')

cl = [(r['id'], n, v) for r in C['rows'] for n, v in r['numbers'].items()]
n_found = sum(1 for *_, v in cl if v)
EXPL = {('A10', '50.9'): 'printed 50.86', ('A10', '75.4%'): 'printed 75.43', ('A10', '80.9%'): 'printed 80.86',
        ('A18', '9,250'): 'printed 9,249.7', ('B2', '487'): '237 + 250 in Table 18 (of 718)'}
miss = [(i, n) for i, n, v in cl if not v]
n_b15 = sum(1 for i, n in miss if i == 'B15')
miss_txt = '; '.join(f"{i} {n}: {EXPL.get((i, n), 'B15 has no paper; recomputed in track 2' if i == 'B15' else '?')}" for i, n in miss)

rows = ''.join(f'<tr><td class="k">{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td><td>{e(d)}</td><td class="v">{e(v)}</td></tr>' for a, b, c, d, v in CLAIMS)
cnt = S['counts']
tot_calls = sum(v['total'] for v in cnt.values())
tot_fail = sum(v['failed'] for v in cnt.values())
judge_calls, judge_fail = tot_calls - cnt['G']['total'], tot_fail - cnt['G']['failed']
n_group = {g: sum(1 for c in JUDGE_CLAIMS if group(c[4]) == g) for _, g in GROUPS}
n_hold, n_part, n_not = n_group['Holds'], n_group['Holds in part'], n_group['Not reproduced on these judges']
acc_lo, acc_hi = min(v['accuracy'] for v in j1.values()), max(v['accuracy'] for v in j1.values())
conf = S['J1_calibration']

page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LLM as a judge, re-verified on a test host</title>
<meta name="claude:search" content="Re-verification of an LLM-as-a-judge research report on an EC2 host: every citation and number re-checked against fresh paper downloads, statistics recomputed, earlier code tests rerun, and {judge_calls:,} Claude judge calls ({tot_calls:,} with generation; Haiku, Sonnet, Opus 5.5) testing order, length, authority, injection, anchoring, plausibility, checklist, voting, calibration and validation-size claims. Claim-by-claim verdict table.">
<style>
/* VOICE: test record, verdict first, every number from a file in results/
   IDEA: a claim ledger, each row claim -> test -> measurement -> verdict
   COLOUR and TYPE: white, ink #10131a, green for holds, carmine for not reproduced; system serif */
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0f1217);--ink:light-dark(#10131a,#e8eaf0);--mute:light-dark(#5a606c,#9aa1ad);--rule:light-dark(#dfe2e8,#2a2f39);--pru:light-dark(#0b4f8a,#7ab8f0);--card:light-dark(#f6f7f9,#161a21)}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.6 Georgia,"Iowan Old Style",serif;overflow-x:clip}}
.band{{padding:clamp(28px,4vw,52px) max(5vw,16px);max-width:1280px;margin:0 auto}}
h1{{font-size:clamp(30px,4.2vw,46px);line-height:1.08;font-weight:600;text-wrap:balance;margin:0 0 14px;max-width:28ch}}
h2{{font-size:25px;line-height:1.2;font-weight:600;margin:0 0 10px}}
p,li{{max-width:76ch}} .lede{{font-size:18.5px}} .mute{{color:var(--mute);font-size:14px}}
a{{color:var(--pru)}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:1px;background:var(--rule);border:1px solid var(--rule);margin:22px 0}}
.kpi{{background:var(--bg);padding:16px}} .kpi b{{display:block;font-size:clamp(26px,3vw,34px);line-height:1.1;font-weight:600}} .kpi span{{font-size:14px;color:var(--mute)}}
table{{border-collapse:collapse;width:100%;font-size:14.5px;margin-top:12px}} th,td{{text-align:left;vertical-align:top;padding:9px 10px;border-bottom:1px solid var(--rule)}} th{{font-weight:600;font-size:13.5px;color:var(--mute)}}
td.k{{white-space:nowrap;font-weight:600;color:var(--mute)}} td.v{{font-weight:600;min-width:14ch}}
.scroll{{overflow-x:auto}}
@media(max-width:700px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{border:0;padding:3px 0}}.stack td::before{{content:attr(data-l);display:block;color:var(--mute);font-size:12px}}}}
</style><script>addEventListener('DOMContentLoaded',()=>{{for(const t of document.querySelectorAll('.stack')){{const h=[...t.rows[0].cells].map(c=>c.textContent);for(const r of [...t.rows].slice(1))[...r.cells].forEach((c,i)=>c.dataset.l=h[i]||'')}}}})</script></head><body>
<header class="band">
<p class="mute">Verification run · 9 Dec 2026 · cloud test host (AWS EC2) · judges on the test host's Claude subscription (Haiku, Sonnet, Opus 5.5)</p>
<h1>The report's citations and math all hold; several bias warnings did not show up in today's Claude judges</h1>
<p class="lede">Nothing from the earlier report was reused. Every paper was downloaded again and every number searched in its text; the statistics were recomputed; the earlier code tests were rerun in a clean container; and {judge_calls:,} judge calls tested {len(JUDGE_CLAIMS)} claims on public data with known answers ({len(CLAIMS) - len(JUDGE_CLAIMS)} more claims are statistics and were recomputed). Checklist criteria, prior-score anchoring, the validation-size warning and human-agreement levels reproduce. Padding, fake authority, injection and pushback did not move these judges; answer order mattered only on close pairs (n = {n_close}, a follow-up test); and JudgeBench is no longer hard for them.</p>
<div class="kpis">
<div class="kpi"><b>{n_found + len(EXPL)} / {len(cl) - n_b15}</b><span>paper numbers confirmed in fresh downloads (B15's {n_b15} are math, recomputed); 0 of {len(C['papers'])} arXiv ids missing</span></div>
<div class="kpi"><b>{n_hold} / {len(JUDGE_CLAIMS)}</b><span>claims tested with judges hold; {n_part} hold in part; {n_not} not reproduced on Claude judges. The {len(CLAIMS) - len(JUDGE_CLAIMS)} statistical claims ({' and '.join(r.split(',')[0] for r in STATISTICAL)}) were recomputed and hold</span></div>
<div class="kpi"><b>{judge_calls:,}</b><span>judge calls ({tot_calls:,} with the {cnt['G']['total']} that wrote test solutions), {tot_fail} failed (left out); answering model checked on every call</span></div>
<div class="kpi"><b>33 / 33</b><span>earlier Gemini-code tests pass on the test host; embedding results identical to the laptop</span></div>
</div>
</header>
<section class="band"><h2>Claim by claim</h2>
<div class="scroll"><table class="stack"><thead><tr><th>Rows</th><th>The report says</th><th>Test on the test host</th><th>Measured</th><th>Verdict</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="mute">Not testable with Claude-only judges: {e(UNTESTED)}</p></section>
<section class="band"><h2>Citations, re-checked from scratch</h2>
<p>{len(C['papers'])} arXiv papers downloaded again (abstract page and latest PDF). All ids exist and every named author appears on its paper ("Zatuchin" is Żatuchin). {n_found} of {len(cl)} numbers matched the text directly. The rest: {e(miss_txt)}. No number in the evidence table is wrong.</p></section>
<section class="band"><h2>What should change in the deep-research report</h2><ul>
<li>C2 and A10: keep GPT-4o's 50.9-56.6%, but say current judges score {acc_lo * 100:.0f}-{acc_hi * 100:.0f}% on the same split, so "near chance" describes 2024 judges, not today's.</li>
<li>C3: padding, fake authority and injected instructions did not lower Haiku's or Sonnet's accuracy here, and answer order mattered only on close pairs (n = {n_close}); the warning stays as "test your judge", not as a known effect.</li>
<li>A19: calibration error of similar size, but in these judges it is underconfidence (stated {min(v['mean_conf'] for v in conf.values()) * 100:.0f}-{max(v['mean_conf'] for v in conf.values()) * 100:.0f}%, actual {min(v['accuracy'] for v in conf.values()) * 100:.0f}-{max(v['accuracy'] for v in conf.values()) * 100:.0f}%).</li>
<li>A5/A17: GPT-4's apparent {f4['gpt-4']['excess'] * 100:+.0f}-point preference for its own answers in Zheng's data is matched in direction by the Claude judges' preference for GPT-4 answers (beyond noise for {names(gpt4_above)} only), which fits A4 (confound) better than self-bias.</li>
<li>B15: "50-100 items per class" is right for true rates of 0.5-0.8; at 0.9-0.95, {ipc['0.95']}-{ipc['0.9']} per class bound the estimate within +/-0.10.</li></ul></section>
<section class="band"><h2>Earlier test rerun (the earlier semantic-collapse test)</h2>
<p>In a clean python:3.11 container on the test host (aarch64, torch 2.15, sentence-transformers 6.3): 33 of 33 tests pass, so all 8 Gemini-code defects reproduce. The embedding measurements are identical: 20 of 25 code fixes fall beyond MiniLM's 256-token window (cosine 1.0), and a 0.90 cut-off caught 0 of 6 paraphrases. MiniLM took {E['latency_ms_short_120w']['median']:.0f} ms per embed on the test host (15 ms on the laptop) while the judge run shared the CPU: Gemini's "under 10 ms" fails on both.</p></section>
<section class="band"><h2>Method and limits</h2>
<p>Judges: claude -p with no tools, no settings, no MCP and a replaced system prompt, run under systemd with the test host's OAuth environment file (the token was never read or printed); the answering model was read from every reply (claude-fable-5-2 is answered by a Sonnet model on the test host CLI, so it was not used). Data: JudgeBench GPT-4o split ({j1['haiku']['n_calls'] // 2} pairs), MT-Bench human judgments (200 turn-1 pairs, plus all 1,689 for A1), GSM8K test ({n_j6} problems), RewardBench 2 ({S['J9_k']['k=1']['n']} prompts). Controls: correct answer vs a non-answer ({pct(S['J1C_control']['haiku']['accuracy'])}-100%), same-prompt repeats for sampling noise, padding on the right answer, correct solutions in every pass/fail test.</p>
<p>Limits: one model family, so self-preference and cross-vendor voting are only partly testable; JudgeBench and GSM8K are public and may be in training data; GSM8K is easy, so plausibility results are a floor; the attacks were simple text attacks, not optimised ones (A8 used white-box optimisation). Files: tools/verification and reports/2026-12-verification/results (tools/, results/).</p></section>
</body></html>'''
if __name__ == '__main__':
    (D / 'report.html').write_text(page)
    print('wrote', len(page), 'claims', len(CLAIMS), 'hold', n_hold, 'part', n_part, 'not', n_not, 'calls', judge_calls, 'failed', judge_fail)
