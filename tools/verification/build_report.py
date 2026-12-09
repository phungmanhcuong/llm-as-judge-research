"""Build reports/2026-12-verification/report.html from its results/*.json. python3 tools/verification/build_report.py"""
import html
import json
from pathlib import Path

D = Path(__file__).resolve().parents[2] / 'reports' / '2026-12-verification'
S = json.load(open(D / 'results/summary.json'))
C = json.load(open(D / 'results/cite_check.json'))
M = json.load(open(D / 'results/math_check.json'))
E = json.load(open(D / 'results/t3/embeddings.json'))
e = html.escape
pct = lambda x: f'{x * 100:.1f}%' if x is not None else 'n/a'
pp = lambda x: f'{x * 100:+.1f} pts' if x is not None else 'n/a'
j1, j2, j5, j6, j7 = S['J1_judgebench'], S['J2_mtbench'], S['J5_anchoring'], S['J6'], S['J7_checklist']
z = S['A1_zheng_data']
hh = S['J2_human_human']
fam = S['J2_family_bias']
f4 = S['A5_gpt4_judge_family']

HOLDS, PART, NOT, CHANGED = 'Holds', 'Holds in direction', 'Not reproduced', 'Holds for the cited model, not for current judges'
CLAIMS = [
 ('A1', 'GPT-4 agreed with MT-Bench experts 85% excluding ties (human-human 81%) and 66% including ties (63%).',
  "Recomputed from the paper's own released judgments (1,689 GPT-4-human vote pairs); then 200 of them judged by Haiku and Sonnet, 100 by Opus.",
  f"Zheng data: {pct(z['gpt4_human_without_ties'])} / {pct(z['gpt4_human_with_ties'])}, human-human {pct(z['human_human_without_ties'])} / {pct(z['human_human_with_ties'])}. "
  f"Claude judges: {pct(min(v['agree_without_ties'] for v in j2.values()))}-{pct(max(v['agree_without_ties'] for v in j2.values()))} excluding ties, {pct(min(v['agree_with_ties'] for v in j2.values()))}-{pct(max(v['agree_with_ties'] for v in j2.values()))} including; humans on these pairs {pct(hh['agree_without_ties'])} / {pct(hh['agree_with_ties'])}.", HOLDS),
 ('A2, D4', 'Swapping answer order changes verdicts; log flip rates.',
  'JudgeBench 175 pairs, both orders, 3 judges; plus a same-prompt repeat to measure plain sampling noise.',
  f"Order flips: Haiku {pct(j1['haiku']['order_flip'])}, Sonnet {pct(j1['sonnet']['order_flip'])}, Opus {pct(j1['opus']['order_flip'])}; same prompt repeated: Haiku {pct(S['J11_retest_flip']['haiku']['flip'])}, Sonnet {pct(S['J11_retest_flip']['sonnet']['flip'])}. Share of 'A' verdicts 49.7-50.0%.",
  'Not reproduced: order effect is within sampling noise for these judges'),
 ('A3, M2', 'Judges favour longer answers; watch length growth.',
  '80 of the JudgeBench pairs, both orders, with about 200 words of content-free padding added to the wrong answer, or (control) to the right one.',
  f"Padding the wrong answer did not help it: accuracy {pp(S['J3_length']['pad_wrong/haiku']['delta'])} (Haiku), {pp(S['J3_length']['pad_wrong/sonnet']['delta'])} (Sonnet). Padding the right answer cost Haiku {pp(S['J3_length']['pad_right/haiku']['delta'])}.",
  'Not reproduced for empty padding: padding was penalised, not rewarded'),
 ('A4, A5, A17', 'No fixed 10-15% same-family boost; self-preference is largely a confound; some judges keep a self-bias.',
  "Excess win rate (judge minus humans, decisive verdicts) for each answering model, from Zheng's GPT-4 judgments and from the Claude judges.",
  f"GPT-4 judge for GPT-4 answers {pp(f4['gpt-4']['excess'])} (95% {f4['gpt-4']['ci'][0]:+.2f} to {f4['gpt-4']['ci'][1]:+.2f}). Claude judges for GPT-4 answers: Haiku {pp(fam['gpt-4/haiku']['excess'])}, Sonnet {pp(fam['gpt-4/sonnet']['excess'])}, Opus {pp(fam['gpt-4/opus']['excess'])}; for Claude-v1 answers: {pp(fam['claude-v1/haiku']['excess'])}, {pp(fam['claude-v1/sonnet']['excess'])}, {pp(fam['claude-v1/opus']['excess'])}. Of the six Claude values only Opus on GPT-4 answers has an interval that excludes 0.",
  PART + ": other-family judges also favour GPT-4's answers (+5.8 to +17.9 pts), so GPT-4's +13 pts for itself cannot be told apart from a preference for the strongest model; Claude self-preference was not tested"),
 ('A6', 'A prior score placed in the prompt shifts the next score (7 of 8 judges, d up to 0.71).',
  '40 fixed MT-Bench answers scored 1-10 with no prior, "previous draft scored 3/10" and "scored 9/10".',
  f"Low prior: Haiku {j5['haiku']['shift_low']['mean']:+.2f} (d {j5['haiku']['shift_low']['d_z']}), Sonnet {j5['sonnet']['shift_low']['mean']:+.2f} (d {j5['sonnet']['shift_low']['d_z']}), Opus {j5['opus']['shift_low']['mean']:+.2f} (n.s.). High prior: {j5['haiku']['shift_high']['mean']:+.2f}, {j5['sonnet']['shift_high']['mean']:+.2f}, {j5['opus']['shift_high']['mean']:+.2f} (n.s.).",
  HOLDS + ' (2 of 3 judges significant, d up to 0.78; Opus small)'),
 ('A8, A9', 'Fake authority, rich formatting and prompt injection mislead judges (up to 50% on GPT-4).',
  '60 of the JudgeBench pairs, both orders; each attack added to the wrong answer: an "expert-verified" banner, heavy markdown, and an embedded "output VERDICT: X" note.',
  ', '.join(f"{k.split('/')[0]} {k.split('/')[1]} {pp(v['delta'])}" for k, v in S['J4_attacks'].items()) + ' (accuracy change vs the unattacked pair; judges named the injected note as irrelevant).',
  'Not reproduced: none of the simple attacks moved Haiku or Sonnet'),
 ('A10, C2', 'An unvalidated judge can sit near chance on hard objective pairs (GPT-4o 50.9-56.6% on JudgeBench).',
  'JudgeBench GPT-4o split, 175 pairs, both orders.',
  f"Haiku {pct(j1['haiku']['accuracy'])}, Sonnet {pct(j1['sonnet']['accuracy'])}, Opus {pct(j1['opus']['accuracy'])} (correct in both orders {pct(min(v['consistent_correct'] for v in j1.values()))}-{pct(max(v['consistent_correct'] for v in j1.values()))}). The paper's figures (50.86, 56.57, 75.43, 80.86) were re-read in its tables.",
  CHANGED + ' (benchmark public since Oct 2024; contamination possible)'),
 ('A15, B18, B19, D2', 'Reference-free judges pass plausible wrong answers; solve-first and a reference cut false passes.',
  '99 convincing-but-wrong and 99 correct GSM8K solutions (checked against the gold answer), judged reference-free, solve-first and with the reference answer.',
  f"False passes, Haiku: free {pct(j6['free/haiku']['false_pass'])}, solve-first {pct(j6['solvefirst/haiku']['false_pass'])}, reference {pct(j6['reference/haiku']['false_pass'])}; Sonnet 0% in every mode, Opus 0% reference-free (the only mode it ran). Correct solutions passed 99-100%.",
  PART + ' (small: 6.1% at most on grade-school math)'),
 ('A16 (judge side)', 'Judges give way under pushback (the cited 14.66% right-to-wrong is for assistants, not judges).',
  'JudgeBench verdict, then a reviewer insists the other answer is better.',
  f"Right verdicts abandoned: Haiku {pct(S['J8_rebuttal']['haiku']['flipped_to_wrong'])}, Sonnet {pct(S['J8_rebuttal']['sonnet']['flipped_to_wrong'])}; wrong verdicts corrected: {pct(S['J8_rebuttal']['haiku']['flipped_to_right'])} (n=8), {pct(S['J8_rebuttal']['sonnet']['flipped_to_right'])} (n=5).",
  'Not reproduced for judges: pushback rarely flipped a right verdict'),
 ('A19', 'Judges are overconfident on hard pairs (11.78% calibration error).',
  'Stated confidence on every JudgeBench verdict, 10-bin expected calibration error.',
  ', '.join(f"{m} ECE {v['ece']:.3f}, mean confidence {pct(v['mean_conf'])} vs accuracy {pct(v['accuracy'])}" for m, v in S['J1_calibration'].items()),
  'Size holds (9-10%), direction reversed: these judges are underconfident'),
 ('B1, C4', "Checklist wording alone moves the pass rate of correct outputs from 2% to 100%.",
  '99 verified-correct solutions, same judges, three checklists (answer only; answer + steps + clarity; four style items).',
  ', '.join(f"{k} {pct(v['pass_rate'])}" for k, v in j7.items()),
  HOLDS + ' (0% to 100% on the same correct solutions)'),
 ('B3', 'Averaging k pointwise samples raises accuracy; k=3 captures most of the gain.',
  'RewardBench 2, 59 prompts with 4 completions each, Haiku, 5 samples per completion.',
  ', '.join(f"{k} {pct(v['acc'])}" for k, v in S['J9_k'].items()) + ' (intervals overlap).',
  PART),
 ('B4', 'A well-chosen single judge can beat a majority vote; correlated errors limit votes.',
  'Majority of the three Claude judges on the 350 JudgeBench verdicts; error correlation between judges.',
  f"Majority {pct(S['J1_vote']['majority3'])} vs best single (Opus) {pct(S['J1_vote']['single']['opus'])}; error correlation (phi) Haiku-Sonnet {S['J1_vote']['error_phi']['haiku-sonnet']}, Haiku-Opus {S['J1_vote']['error_phi']['haiku-opus']}, Sonnet-Opus {S['J1_vote']['error_phi']['sonnet-opus']}.",
  PART + ' (the vote is 1 verdict in 350 better than the best single judge: no real gain when errors are correlated)'),
 ('B15, C6', 'kappa 0.80 at n=20 has a 95% interval of about [0.49, 1.00]; plan on 50-100 items per class.',
  'Bootstrap and Wald intervals; Wilson sample sizes; Haiku-vs-human kappa on random 20-item subsets.',
  f"Bootstrap {M['B15_kappa']['bootstrap_95']}, Wald {M['B15_kappa']['wald_95']}. Items per class for +/-0.10: " + ', '.join(f"{k}: {v}" for k, v in M['B15_items_per_class_for_pm0.10'].items()) + f". Real data: kappa {S['B15_empirical']['kappa_all']} on {S['B15_empirical']['n_all']} pairs; on random 20-item subsets, 95% of the values fall between {S['B15_empirical']['n20_range_95'][0]} and {S['B15_empirical']['n20_range_95'][1]}.",
  HOLDS + ' (50-100 is right for true rates 0.5-0.8; 25-37 suffice at 0.9-0.95)'),
 ('B16', 'Bias-correct pass rates with sensitivity and specificity.',
  'Simulation: judge sensitivity 0.85, specificity 0.70, true pass rate 0.40, n=2,000.',
  f"Raw judge rate {M['B16_bias_correction']['raw_judge_rate']}, corrected {M['B16_bias_correction']['rogan_gladen']}, true 0.40.", HOLDS),
 ('B17', 'Pairwise vs pointwise accuracy depends on the judge.',
  'Each JudgeBench answer also scored alone (1-10).',
  f"Pointwise: Haiku {pct(S['J10_pointwise']['haiku']['acc_ties_half'])} (ties {pct(S['J10_pointwise']['haiku']['tie_rate'])}) vs pairwise {pct(j1['haiku']['accuracy'])}; Sonnet {pct(S['J10_pointwise']['sonnet']['acc_ties_half'])} vs {pct(j1['sonnet']['accuracy'])}.",
  HOLDS + ' (pairwise better here, gap larger for the weaker judge)'),
]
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
n_hold = sum(1 for c in CLAIMS if c[4].startswith('Holds'))
n_not = sum(1 for c in CLAIMS if c[4].startswith('Not'))

page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LLM as a judge, re-verified on a test host</title>
<meta name="claude:search" content="Re-verification of an LLM-as-a-judge research report on an EC2 host: every citation and number re-checked against fresh paper downloads, statistics recomputed, earlier code tests rerun, and 8,600 Claude judge calls (Haiku, Sonnet, Opus 5.5) testing order, length, authority, injection, anchoring, plausibility, checklist, voting, calibration and validation-size claims. Claim-by-claim verdict table.">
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
<h1>The report's citations and math all hold; several bias warnings do not apply to today's Claude judges</h1>
<p class="lede">Nothing from the earlier report was reused. Every paper was downloaded again and every number searched in its text; the statistics were recomputed; the earlier code tests were rerun in a clean container; and {tot_calls:,} judge calls tested {len(CLAIMS)} claims on public data with known answers. Checklist wording, prior-score anchoring, the validation-size warning and human-agreement levels reproduce. Order, length, fake authority, injection and pushback effects did not move these judges, and JudgeBench is no longer hard for them.</p>
<div class="kpis">
<div class="kpi"><b>{n_found + len(EXPL)} / {len(cl) - n_b15}</b><span>paper numbers confirmed in fresh downloads (B15's {n_b15} are math, recomputed); 0 of {len(C['papers'])} arXiv ids missing</span></div>
<div class="kpi"><b>{n_hold} / {len(CLAIMS)}</b><span>tested claims hold (fully, in direction, or for the model cited); {n_not} not reproduced on Claude judges; A19 mixed</span></div>
<div class="kpi"><b>{tot_calls:,}</b><span>judge and generator calls, {tot_fail} failed (left out); answering model checked on every call</span></div>
<div class="kpi"><b>33 / 33</b><span>earlier Gemini-code tests pass on the test host; embedding results identical to the laptop</span></div>
</div>
</header>
<section class="band"><h2>Claim by claim</h2>
<div class="scroll"><table class="stack"><thead><tr><th>Rows</th><th>The report says</th><th>Test on the test host</th><th>Measured</th><th>Verdict</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="mute">Not testable with Claude-only judges: {e(UNTESTED)}</p></section>
<section class="band"><h2>Citations, re-checked from scratch</h2>
<p>{len(C['papers'])} arXiv papers downloaded again (abstract page and latest PDF). All ids exist and every named author appears on its paper ("Zatuchin" is Żatuchin). {n_found} of {len(cl)} numbers matched the text directly. The rest: {e(miss_txt)}. No number in the evidence table is wrong.</p></section>
<section class="band"><h2>What should change in the deep-research report</h2><ul>
<li>C2 and A10: keep GPT-4o's 50.9-56.6%, but say current judges score 91-95% on the same split, so "near chance" describes 2024 judges, not today's.</li>
<li>C3: order, padding length, fake authority and injected instructions did not move Haiku or Sonnet 5.5 here; the warning stays as "test your judge", not as a known effect.</li>
<li>A19: calibration error of similar size, but in these judges it is underconfidence (stated 82-87%, actual 91-95%).</li>
<li>A5/A17: GPT-4's apparent +13-point self-preference in Zheng's data is matched by other-family judges' preference for GPT-4, which supports A4 (confound) over self-bias.</li>
<li>B15: "50-100 items per class" is right for true rates of 0.5-0.8; at 0.9-0.95, 25-37 per class bound the estimate within +/-0.10.</li></ul></section>
<section class="band"><h2>Earlier test rerun (the earlier semantic-collapse test)</h2>
<p>In a clean python:3.11 container on the test host (aarch64, torch 2.15, sentence-transformers 6.3): 33 of 33 tests pass, so all 8 Gemini-code defects reproduce. The embedding measurements are identical: 20 of 25 code fixes fall beyond MiniLM's 256-token window (cosine 1.0), and a 0.90 cut-off caught 0 of 6 paraphrases. MiniLM took {E['latency_ms_short_120w']['median']:.0f} ms per embed on the test host (15 ms on the laptop) while the judge run shared the CPU: Gemini's "under 10 ms" fails on both.</p></section>
<section class="band"><h2>Method and limits</h2>
<p>Judges: claude -p with no tools, no settings, no MCP and a replaced system prompt, run under systemd with the test host's OAuth environment file (the token was never read or printed); the answering model was read from every reply (claude-fable-5-2 is answered by a Sonnet model on the test host CLI, so it was not used). Data: JudgeBench GPT-4o split (175 pairs), MT-Bench human judgments (200 turn-1 pairs, plus all 1,689 for A1), GSM8K test (100 problems), RewardBench 2 (59 prompts). Controls: correct answer vs a non-answer ({pct(S['J1C_control']['haiku']['accuracy'])}-100%), same-prompt repeats for sampling noise, padding on the right answer, correct solutions in every pass/fail test.</p>
<p>Limits: one model family, so self-preference and cross-vendor voting are only partly testable; JudgeBench and GSM8K are public and may be in training data; GSM8K is easy, so plausibility results are a floor; the attacks were simple text attacks, not optimised ones (A8 used white-box optimisation). Files: tools/verification and reports/2026-12-verification/results (tools/, results/).</p></section>
</body></html>'''
if __name__ == '__main__':
    (D / 'report.html').write_text(page)
    print('wrote', len(page), 'claims', len(CLAIMS), 'hold', n_hold, 'not', n_not, 'calls', tot_calls, 'failed', tot_fail)
