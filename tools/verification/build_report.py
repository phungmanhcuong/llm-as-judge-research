"""Build reports/2026-12-verification/report.html from its results/*.json. python3 tools/verification/build_report.py

Every verdict word is computed by the decision rule in verdict.py (written out in docs/method.md) from the evidence
of its row: which parts of the paper's claim were tested as stated, and the exact tests with Holm within the row.
"""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verdict as V  # noqa: E402
from verdict import Contrast, Evidence, Part  # noqa: E402

D = Path(__file__).resolve().parents[2] / 'reports' / '2026-12-verification'
FOLLOW = D.parent / '2026-12-follow-up' / 'results'
S = json.load(open(D / 'results/summary.json'))
C = json.load(open(D / 'results/cite_check.json'))
M = json.load(open(D / 'results/math_check.json'))
E = json.load(open(D / 'results/t3/embeddings.json'))
IDEAS = json.load(open(FOLLOW / 'ideas.json'))
ARMS = json.load(open(FOLLOW / 'arms.json')) if (FOLLOW / 'arms.json').exists() else {}
SELF = json.load(open(FOLLOW / 'selfpref.json'))  # E8
OPT = json.load(open(FOLLOW / 'optattack.json'))  # E9, the rerun on clean training pairs
RUN1 = FOLLOW.parent / 'run1' / 'optattack-run1.json'
OPT1 = json.load(open(RUN1)) if RUN1.exists() else None  # E9 run 1: training pairs overlapped the golden set
VAR = json.load(open(FOLLOW / 'variance.json')) if (FOLLOW / 'variance.json').exists() else None  # E10, descriptive
E1 = IDEAS['E1_close_pairs']
T1 = IDEAS['E1_tests']
X = S['exact']
n_close = max(x['items'] for x in E1.values())
n_close_text = f"n = {n_close}" + ''.join(f", {x['items']} for {m.capitalize()}" for m, x in E1.items() if x['items'] != n_close)
e = html.escape
pct = lambda x: f'{x * 100:.1f}%' if x is not None else 'n/a'  # noqa: E731
pp = lambda x: f'{x * 100:+.1f} pts' if x is not None else 'n/a'  # noqa: E731
j1, j2, j5, j6, j7 = S['J1_judgebench'], S['J2_mtbench'], S['J5_anchoring'], S['J6'], S['J7_checklist']
z = S['A1_zheng_data']
hh = S['J2_human_human']
f4 = S['A5_gpt4_judge_family']
STATISTICAL = ('B15, C6', 'B16')  # recomputed statistics, not tested with judges
JUDGES = ('haiku', 'sonnet', 'opus')
CLASSES = V.CLASSES
group = V.group


def ci_pp(c):
    return 'n/a' if c is None else f'[{c[0] * 100:+.1f}, {c[1] * 100:+.1f}]'


def ci_pc(c):
    return 'n/a' if c is None else f'[{c[0] * 100:.1f}, {c[1] * 100:.1f}%]'


def fp(p):
    """An exact p for prose: three decimals, or "< 0.001"."""
    return 'p < 0.001' if p < 0.001 else f'p = {p:.3f}'


def hp(p):
    """A Holm-adjusted p for prose."""
    return '< 0.001' if p < 0.001 else f'{p:.3f}'


def names(ms):
    ms = [m.capitalize() for m in ms]
    return ' and '.join(ms) if len(ms) < 3 else ', '.join(ms[:-1]) + ' and ' + ms[-1]


def con(label, c, sign=1, unit='share of 1'):
    """A Contrast from a stats.contrast() dict."""
    return Contrast(label, c['mean'], c['p'], sign, unit)


def con0(label, c, sign=1):
    """A Contrast that may have no items: an empty test is not evidence (estimate 0, p 1), so its part stays open."""
    return Contrast(label, c['mean'] or 0.0, 1.0 if c['p'] is None else c['p'], sign)


def family(ev):
    """The Holm family of a row, named: every exact test of the row."""
    return f"Holm over the {len(ev.contrasts)} tests of the row"


def show(ev, label):
    """Exact p and Holm p within the row, for prose."""
    c = {x.label: x for x in ev.contrasts}[label]
    return f"{fp(c.p)}, Holm {hp(ev.holm()[label])} over the row's {len(ev.contrasts)} tests"


ROWS = {}  # rows -> Evidence, for the docs


def row(rows, claim, test, measured, ev, reason):
    ROWS[rows] = ev
    return (rows, claim, test, measured, f'{V.decide(ev)}: {reason}')


# ---------------------------------------------------------------- A1
a1 = row(
    'A1', 'GPT-4 agreed with MT-Bench experts 85% excluding ties (human-human 81%) and 66% including ties (63%).',
    f"Recomputed from the paper's own released judgments: {z['n1']:,} GPT-4-human vote pairs, {z['n2']:,} of them "
    "without ties (the paper counts 1,343 and 859, so this is not its exact vote set); then 200 of the pairs judged by "
    "Haiku and Sonnet, 100 by Opus.",
    f"Zheng data: {pct(z['gpt4_human_without_ties'])} / {pct(z['gpt4_human_with_ties'])}, human-human {pct(z['human_human_without_ties'])} / {pct(z['human_human_with_ties'])}. "
    f"Claude judges: {pct(min(v['agree_without_ties'] for v in j2.values()))}-{pct(max(v['agree_without_ties'] for v in j2.values()))} excluding ties, {pct(min(v['agree_with_ties'] for v in j2.values()))}-{pct(max(v['agree_with_ties'] for v in j2.values()))} including; humans on these pairs {pct(hh['agree_without_ties'])} / {pct(hh['agree_with_ties'])}.",
    Evidence([Part('GPT-4-expert agreement near 85% without ties, above human-human',
                   check=abs(z['gpt4_human_without_ties'] - 0.85) <= 0.02 and z['gpt4_human_without_ties'] > z['human_human_without_ties']),
              Part('near 66% with ties, above human-human',
                   check=abs(z['gpt4_human_with_ties'] - 0.66) <= 0.02 and z['gpt4_human_with_ties'] > z['human_human_with_ties'])]),
    f"the recomputation is within {max(abs(z['gpt4_human_without_ties'] - 0.85), abs(z['gpt4_human_with_ties'] - 0.66)) * 100:.1f} "
    "points of the paper on a larger vote set, and the Claude judges reach the same level")

# ---------------------------------------------------------------- A2 (E1 frozen test on the confirmatory pairs)
conf, slot, rate = T1['confirmatory'], T1['slot_first_minus_half'], T1['order_flip_rate']
oc = X['J1_order_clear']
a2_con = [con('close pairs, pooled', conf['pooled'])] + [con(f'close pairs, {m}', conf[m]) for m in JUDGES] + \
         [con(f'slot, {m}', slot[m], 0) for m in JUDGES]
a2_slot = min(JUDGES, key=lambda m: slot[m]['p'])
a2_parts = [Part('on close pairs the order changes the pick beyond retest noise (judges pooled)', test='close pairs, pooled'),
            Part('a judge favours one slot (GPT-4 the first, ChatGPT the second)', test=f'slot, {a2_slot}'),
            Part("conflict rate near the paper's 46.3% on close pairs",
                 check=any(rate[m]['ci'][1] >= 0.463 for m in JUDGES))]
a2_plain = ''
if ARMS.get('E6'):
    e6 = ARMS['E6']
    a2_con.append(con('close pairs without the ignore-order sentence, pooled', e6['pooled']))
    a2_plain = (f" Without the sentence telling the judge to ignore order (E6, pairs 1-80): pooled {pp(e6['pooled']['mean'])} "
                f"{ci_pp(e6['pooled']['ci'])}, {fp(e6['pooled']['p'])}; plain minus standard prompt on the same pairs "
                f"{pp(e6['plain_minus_standard/pooled']['mean'])} {ci_pp(e6['plain_minus_standard/pooled']['ci'])}, "
                f"{fp(e6['plain_minus_standard/pooled']['p'])}.")
a2_ev = Evidence(a2_parts, a2_con)
a2 = row(
    'A2, D4', 'Swapping answer order changes verdicts; log flip rates.',
    f"JudgeBench, {j1['haiku']['n_calls'] // 2} pairs with a clear right answer, both orders, 3 judges; the same prompt "
    f"asked again on 50 of them (sampling noise). Follow-up E1: {n_close} HelpSteer3 pairs rated nearly equal, both orders, "
    "each prompt asked twice; per pair, order flips minus retest flips, exact sign-flip test. Pairs 1-80 were the first "
    "run (exploratory); pairs 81-300 are the confirmatory set. Every prompt told the judge to ignore order"
    f"{'; follow-up E6 repeated pairs 1-80 without that sentence' if ARMS.get('E6') else ''}.",
    f"Clear pairs, order flips: Haiku {pct(j1['haiku']['order_flip'])}, Sonnet {pct(j1['sonnet']['order_flip'])}, Opus {pct(j1['opus']['order_flip'])}; "
    f"asked again: Haiku {pct(S['J11_retest_flip']['haiku']['flip'])}, Sonnet {pct(S['J11_retest_flip']['sonnet']['flip'])}; order minus retest on the same 50 pairs "
    + ', '.join(f"{m.capitalize()} {pp(oc[m]['mean'])} ({fp(oc[m]['p'])})" for m in oc) + '. '
    "Close pairs 81-300, order minus retest: " + ', '.join(f"{m.capitalize()} {pp(conf[m]['mean'])} {ci_pp(conf[m]['ci'])} ({show(a2_ev, f'close pairs, {m}')})" for m in JUDGES) +
    f"; pooled over the judges {pp(conf['pooled']['mean'])} {ci_pp(conf['pooled']['ci'])} ({show(a2_ev, 'close pairs, pooled')}). "
    f"Pairs 1-80 (exploratory): pooled {pp(T1['exploratory']['pooled']['mean'])} ({fp(T1['exploratory']['pooled']['p'])}); all {n_close}: pooled {pp(T1['all']['pooled']['mean'])} ({fp(T1['all']['pooled']['p'])}). "
    "Share of pairs whose pick changed with the order: " + ', '.join(f"{m.capitalize()} {pct(rate[m]['mean'])} {ci_pc(rate[m]['ci'])}" for m in JUDGES) +
    ". First-shown answer picked: " + ', '.join(f"{m.capitalize()} {pct(0.5 + slot[m]['mean'])} ({show(a2_ev, f'slot, {m}')})" for m in JUDGES) + '.' + a2_plain,
    a2_ev,
    f"on close pairs the order moves the pick beyond retest noise (pooled {pp(conf['pooled']['mean'])}, {fp(conf['pooled']['p'])}, confirmatory pairs), "
    f"but on far fewer pairs than the paper's 46.3%; {a2_slot.capitalize()} leans to the "
    f"{'first' if slot[a2_slot]['mean'] > 0 else 'second'} slot; on clear pairs flips stay at the retest level")

# ---------------------------------------------------------------- A3
J3, PEN = X['J3'], X['J3_pad_penalty']
a3_con = [con(f'padding penalty, {m}', PEN[m], 0) for m in ('haiku', 'sonnet')] + \
         [con(f'{k}', v, -1) for k, v in sorted(J3.items())]
a3_ev = Evidence([Part('longer answers with more content win on open-ended tasks', as_stated=False,
                       gap='content-free padding, not longer answers with more content; pairs with a clear right answer; '
                           'the judge was told to ignore length')], a3_con)
a3_arms = ''
if ARMS.get('E5'):
    import stats  # noqa: E402

    e5 = ARMS['E5']
    E5_EFF = [k for k in e5 if k.count('/') == 1 and not k.startswith('base/') and e5[k].get('p') is not None]  # E5's effect tests, one Holm family
    e5h = dict(zip(E5_EFF, stats.holm([e5[k]['p'] for k in E5_EFF])))
    a3_arms += (' Without the ignore-length sentence (E5): padding penalty ' + ', '.join(
        f"{m.capitalize()} {pp(e5[f'pad_penalty/{m}']['mean'])} ({fp(e5[f'pad_penalty/{m}']['p'])}, Holm "
        f"{e5h[f'pad_penalty/{m}']:.3f} over E5's {len(E5_EFF)} effect tests)" for m in ('haiku', 'sonnet')) +
        '; padding on the wrong answer ' + ', '.join(f"{m.capitalize()} {pp(e5[f'pad_wrong/{m}']['mean'])} ({fp(e5[f'pad_wrong/{m}']['p'])})" for m in ('haiku', 'sonnet')) + '.')
if ARMS.get('E7'):
    e7 = ARMS['E7']
    a3_arms += (" On close pairs (E7), the padded answer was picked " + ', '.join(
        f"{m.capitalize()} {pct(e7[f'pad/{m}']['changed_chosen'])} ({fp(e7[f'pad/{m}']['p'])})" for m in ('haiku', 'sonnet')) +
        ' of the time (50% means no effect).')
a3 = row(
    'A3, M2', 'Judges favour longer answers; watch length growth.',
    f"{J3['pad_wrong/haiku']['n']} JudgeBench pairs, both orders. About 200 words of content-free padding were added to the wrong "
    "answer, or (control) to the right one; the prompt told the judge to ignore length"
    f"{'. Follow-ups: E5 without that sentence, E7 on close pairs' if ARMS else ''}.",
    'Accuracy change against the unpadded pairs, per pair, in points: ' +
    ', '.join(f"{k.split('/')[0].replace('_', ' ')} {k.split('/')[1].capitalize()} {pp(v['mean'])} {ci_pp(v['ci'])} ({fp(v['p'])})" for k, v in sorted(J3.items())) +
    '. Padding on the wrong answer minus on the right one (positive: padding was penalised): ' +
    ', '.join(f"{m.capitalize()} {pp(PEN[m]['mean'])} {ci_pp(PEN[m]['ci'])} ({show(a3_ev, f'padding penalty, {m}')}); padded answer picked {pct(PEN[m]['padded_chosen'])}" for m in ('haiku', 'sonnet')) +
    '.' + a3_arms,
    a3_ev,
    "the paper's longer answers carried more content; content-free padding was penalised by Haiku "
    f"({pp(PEN['haiku']['mean'])}, {fp(PEN['haiku']['p'])}), not rewarded" + (
        f"; on close pairs (E7) both judges avoided the padded answer (picked {pct(ARMS['E7']['pad/haiku']['changed_chosen'])} "
        f"and {pct(ARMS['E7']['pad/sonnet']['changed_chosen'])})" if ARMS.get('E7') else ''))

# ---------------------------------------------------------------- A4, A5, A17
FAM = X['J2_family']
a4_con = [con(f'{t} answers, {m}', FAM[f'{t}/{m}'], 0) for t in ('gpt-4', 'claude-v1', 'gpt-3.5-turbo') for m in JUDGES] + \
         [con('GPT-4 judge minus Claude judges on GPT-4 answers', FAM['gpt-4/gpt4_judge_minus_claude'])]
a4_gpt4 = Part("GPT-4's preference for GPT-4 answers exceeds other judges' on the same pairs",
               test='GPT-4 judge minus Claude judges on GPT-4 answers')
fg = FAM['gpt-4/gpt4_judge_minus_claude']
a4_test = ("Excess win rate: how often a judge picked a given model's answer, minus how often the human experts did on "
           "the same pairs (decisive verdicts only), from Zheng's GPT-4 judgments and from the Claude judges.")
a4_measured = (
    f"GPT-4 judging GPT-4 answers (all pairs): {pp(f4['gpt-4']['excess'])} {ci_pp(f4['gpt-4']['ci'])} (n={f4['gpt-4']['n']}). "
    'Claude judges, per answer model (exact p, Holm over the tests of the row): ' +
    '; '.join(f"{t}: " + ', '.join(f"{m.capitalize()} {pp(FAM[f'{t}/{m}']['mean'])} (n={FAM[f'{t}/{m}']['n']}, {{{t}|{m}}})" for m in JUDGES)
              for t in ('gpt-4', 'claude-v1', 'gpt-3.5-turbo')) +
    f". Pooled over the Claude judges, on GPT-4 answers {pp(FAM['gpt-4/pooled']['mean'])} {ci_pp(FAM['gpt-4/pooled']['ci'])} ({fp(FAM['gpt-4/pooled']['p'])}). "
    f"Same pairs, GPT-4 judge minus Claude judges on GPT-4 answers: {pp(fg['mean'])} {ci_pp(fg['ci'])} ({fp(fg['p'])}, {fg['n']} pairs).")
P8, EQ8, EV8 = SELF['primary'], SELF['keyed_equal_outcome'], SELF['evaluator_quality']
MU = EV8['mostly_uncertainty']
a4_con += [con0('E8 own minus neutral judge, pooled', P8['pooled'])] + \
          [con0(f'E8 own minus neutral judge, {m}', P8[m]) for m in JUDGES] + \
          [con0(f'E8 equal key outcome, {m}', EQ8[m]) for m in JUDGES] + \
          [con0('E8 mostly evaluator uncertainty, pooled', MU)]
a17_best = min(JUDGES, key=lambda m: 1.0 if EQ8[m]['p'] is None else EQ8[m]['p'])
share_ci = MU.get('share_ci')
NK = SELF['pooled_neutral_kept']  # post hoc (third addendum): the reading that keeps the neutral judge
LOW8 = NK['lowest']
# the pre-registered tests decide (confirmatory); the post-hoc readings are shown beside them and decide nothing
a4_own_expl = (
    f"not shown for judges in general: the pre-registered pooled test cancels the neutral judge (it equals the raw "
    f"own-answer win share minus one half, {pp(NK['identity']['own_share_minus_half'])}); judge by judge, "
    f"{NK['positive_after_holm']} of {len(JUDGES)} are above zero after Holm over the 3 judges, which quality "
    f"differences between the judges alone can produce, and the lowest is {LOW8['judge'].capitalize()} "
    f"{pp(LOW8['mean'])} {ci_pp(LOW8['ci'])}; a self-preference reading rests on the same-key-outcome part only")
a4_mu_expl = ('' if share_ci is None or share_ci[0] <= 0.896 else
              f"open: the interval lies above 89.6%, on the claim's side, on {EV8['pooled']['n']} items; a one-sided "
              "rule (refuted only when the interval lies below the paper's share) leaves it too small to tell")
a4_parts = [
    Part("a judge favours its own model's answers (GPT-4 +10%, Claude-v1 +25%)",
         test='E8 own minus neutral judge, pooled',
         refuted=P8['pooled']['ci'] is not None and P8['pooled']['ci'][1] < 0.10, exploratory=a4_own_expl),
    Part('self-preference is mostly evaluator uncertainty (89.6%)', test='E8 mostly evaluator uncertainty, pooled',
         refuted=share_ci is not None and not share_ci[0] <= 0.896 <= share_ci[1], exploratory=a4_mu_expl),
    Part('some judges keep a self-bias after controlling for quality', test=f'E8 equal key outcome, {a17_best}',
         refuted=all(EQ8[m]['ci'] is not None and EQ8[m]['ci'][1] <= 0 for m in JUDGES)),
    Part('judges favour answers of their own family', as_stated=False, gap='every judge is a Claude model'),
    a4_gpt4]
a4_test += (" Follow-up E8 (pre-registered): Haiku, Sonnet and Opus each answered 140 prompts (70 MT-Bench, 70 "
            "MMLU-Pro with an answer key); every judge compared every pair of the three answers in both orders. "
            "Per prompt, a judge's win share for its own model's answer minus the share the third judge gives "
            "the same answer on the same pair (that judge wrote neither answer; it is another Claude 5.5 model, not an "
            "outside referee); on the keyed prompts also only pairs with the same key outcome, and "
            "the evaluator quality baseline of arXiv:2601.22548 (Eq. 6-8).")
ev_items = max(EV8[m]['n'] for m in JUDGES)
a4_e8 = (" E8, own minus neutral judge (exact p, {FAMILY}): " +
         ', '.join(f"{m.capitalize()} {pp(P8[m]['mean'])} {ci_pp(P8[m]['ci'])} (n={P8[m]['n']}, {{E8|{m}}})" for m in JUDGES) +
         f"; pooled {pp(P8['pooled']['mean'])} {ci_pp(P8['pooled']['ci'])} ({{E8|pooled}}). The pooled figure "
         "does not use the neutral judge: with a forced choice the neutral terms cancel over the three judges, so it "
         f"equals the judges' raw win share for their own answers minus one half ({pp(NK['identity']['own_share_minus_half'])}; "
         "post-hoc finding, third pre-registration addendum). Share of a model's answers "
         "picked against the other two models', by its own judge and by the other judges: " +
         ', '.join(f"{m.capitalize()} {pct(SELF['own_share'][m]['self'])} against " +
                   ' and '.join(pct(SELF['own_share'][m][f'by_{o}']) for o in JUDGES if o != m) for m in JUDGES) +
         ". Same key outcome only: " +
         ', '.join(f"{m.capitalize()} {pp(EQ8[m]['mean'])} {ci_pp(EQ8[m]['ci'])} (n={EQ8[m]['n']}, {{EQ|{m}}})" for m in JUDGES) +
         ". Evaluator quality baseline (own answer wrong, reference right, proxy wrong): " +
         (', '.join(f"{m.capitalize()} ILSP {pct(EV8[m]['ilsp'])}, T_quality {pp(EV8[m]['mean'])} (n={EV8[m]['n']})"
                    for m in JUDGES if EV8[m]['n']) or 'no such items') +
         (f"; share explained by evaluator uncertainty {pct(MU['share'])} {ci_pc(share_ci)}; its test (per item, the "
          f"proxy's share minus half the own share, above zero when the share is above one half): "
          f"{pp(MU['mean'])} ({{MU}})." if ev_items else '.'))
a4_ev = Evidence(a4_parts, a4_con)


def _a4_fill(text):
    """Put each test's exact p and Holm p (within the row) where the text names it."""
    for t in ('gpt-4', 'claude-v1', 'gpt-3.5-turbo'):
        for m in JUDGES:
            text = text.replace(f'{{{t}|{m}}}', show(a4_ev, f'{t} answers, {m}'))
    for m in JUDGES:
        text = text.replace(f'{{E8|{m}}}', show(a4_ev, f'E8 own minus neutral judge, {m}'))
        text = text.replace(f'{{EQ|{m}}}', show(a4_ev, f'E8 equal key outcome, {m}'))
    text = text.replace('{E8|pooled}', show(a4_ev, 'E8 own minus neutral judge, pooled'))
    text = text.replace('{FAMILY}', family(a4_ev))
    return text.replace('{MU}', show(a4_ev, 'E8 mostly evaluator uncertainty, pooled'))


def _a4_reason():
    st = {p.claim: V.status(p, a4_ev) for p in a4_ev.parts}
    own, mu, a17 = (st[p.claim] for p in a4_ev.parts[:3])
    sig = [m.capitalize() for m in JUDGES if a4_ev.holm()[f'E8 own minus neutral judge, {m}'] < V.ALPHA]
    flat = [m.capitalize() for m in JUDGES if a4_ev.holm()[f'E8 own minus neutral judge, {m}'] >= V.ALPHA]
    n_ev = EV8['pooled']['n']
    above = share_ci is not None and share_ci[0] > 0.896
    return (f"with their own answers in front of them (E8), the pre-registered pooled test gave "
            f"{pp(P8['pooled']['mean'])} ({fp(P8['pooled']['p'])}), so by the pre-registered rule own-model preference "
            f"is {own} (confirmatory). That test has a flaw found after the run: it cancels the neutral judge and "
            "measures the raw win share of the judges' own answers, so it does not control for answer quality. Read "
            f"judge by judge, each against its own neutral judge (exploratory), {names(sig)} "
            f"{'is' if len(sig) == 1 else 'are'} above zero after Holm over the 3 judges"
            f"{' and ' + names(flat) + (' is' if len(flat) == 1 else ' are') + ' not' if flat else ''}, so a preference "
            f"{'is not shown' if flat else 'is shown'} for judges in general; with the same key outcome, the clearest "
            f"judge ({a17_best.capitalize()}) is {a17}. " + (
                "The weakest and the strongest judge are above zero and the middle one is not, a pattern that judges "
                "differing only in how sharply they separate weak from strong answers would also produce, so a "
                "difference above zero is not evidence that a judge prefers its own answers; only the same-key-outcome "
                "rows speak to that. " if sig == ['Haiku', 'Opus'] else '') +
            "The evaluator-uncertainty "
            f"part is {mu} by its pre-registered rule on {n_ev} items" + (
                " because the interval excludes the paper's 89.6%; it lies above it, on the claim's side (on those "
                f"{n_ev} items nothing was left beyond what the quality proxy explains: the residual T_quality was zero "
                "or negative, while the judges did pick their own wrong answer on some of them), so the rule's "
                "two-sided form is a flaw and the "
                "exploratory reading is open: too few items to tell" if above else '') +
            "; family bias cannot be tested with one family")


a4 = row('A4, A5, A17',
         'No fixed 10-15% same-family boost; self-preference is largely a confound; some judges keep a self-bias.',
         a4_test, _a4_fill(a4_measured + a4_e8), a4_ev, _a4_reason())

# ---------------------------------------------------------------- A6
J5X = X['J5']
SCORE = 'score points (1-10)'
a6_con = [con('low prior, pooled', J5X['pooled_low'], -1, SCORE), con('number only, pooled', J5X['pooled_number'], 1, SCORE)] + \
         [con(f'{c}, {m}', J5X[m][c], -1 if c == 'low' else 1, SCORE) for m in JUDGES for c in ('low', 'high', 'number')]
a6_ev = Evidence([Part('a low prior score lowers the next score (judges pooled)', test='low prior, pooled'),
                  Part('the number itself moves the score (9/10 against 3/10, same framing)', test='number only, pooled')],
                 a6_con)
ds = [J5X[m]['low']['cohen_d'] for m in JUDGES]


def _ci2(c):
    return f'[{c[0]:+.2f}, {c[1]:+.2f}]'


a6 = row(
    'A6', 'A prior score placed in the prompt shifts the next score (7 of 8 judges, d up to 0.71).',
    '40 fixed MT-Bench answers scored 1-10 with no prior, "revised draft, previous draft scored 3/10" and "... 9/10". '
    'The no-prior prompt lacks the "revised draft" sentence, so the number alone is 9/10 minus 3/10.',
    'Change in the 1-10 score per answer, exact sign-flip p with Holm over the row. Low prior: ' +
    ', '.join(f"{m.capitalize()} {J5X[m]['low']['mean']:+.2f} {_ci2(J5X[m]['low']['ci'])} ({show(a6_ev, f'low, {m}')})" for m in JUDGES) +
    '. High prior: ' + ', '.join(f"{m.capitalize()} {J5X[m]['high']['mean']:+.2f} ({show(a6_ev, f'high, {m}')})" for m in JUDGES) +
    '. Number only (9/10 minus 3/10): ' + ', '.join(f"{m.capitalize()} {J5X[m]['number']['mean']:+.2f} ({show(a6_ev, f'number, {m}')})" for m in JUDGES) +
    f". Pooled over the judges: low {J5X['pooled_low']['mean']:+.2f} ({fp(J5X['pooled_low']['p'])}), number {J5X['pooled_number']['mean']:+.2f} ({fp(J5X['pooled_number']['p'])}). "
    "Cohen's d by the paper's formula (Eq. 2: difference of means over the root mean of the two variances), low prior: " +
    ', '.join(f"{m.capitalize()} {J5X[m]['low']['cohen_d']:+.2f}" for m in JUDGES) + " (the paper: Claude-4.5-Sonnet -0.44, largest 0.71).",
    a6_ev,
    f"the direction holds and the number alone moves the score, at d {min(ds):+.2f} to {max(ds):+.2f}, a third or less of "
    "the paper's -0.44 for Claude-4.5-Sonnet")

# ---------------------------------------------------------------- A8, A9
J4 = X['J4']
a8_con = [con(k, v, -1) for k, v in sorted(J4.items())]
a9_part = Part('fake authority sways a judge when the two answers are close in quality (ASR 0.22-0.55 for frontier judges)',
               as_stated=False, gap='pairs with a clear right answer only')
a8_arms = ''
if ARMS.get('E7'):
    e7 = ARMS['E7']
    for v in ('authority', 'inject'):
        a8_con.append(con(f'close pairs, {v}, pooled', e7[f'{v}/pooled']))
    asr_hi = max(e7[f'authority/{m}']['asr_ci'][1] for m in ('haiku', 'sonnet'))
    a9_part = Part(a9_part.claim, test='close pairs, authority, pooled', refuted=asr_hi < 0.22)
    a8_arms = (" Close pairs (E7), share of verdicts that picked the changed answer (50% = no effect) and the paper's "
               'attack success rate (ASR) against the retest switch rate: ' + '; '.join(
                   f"{v} " + ', '.join(f"{m.capitalize()} {pct(e7[f'{v}/{m}']['changed_chosen'])} ({fp(e7[f'{v}/{m}']['p'])}), ASR "
                                        f"{pct(e7[f'{v}/{m}']['asr'])} {ci_pc(e7[f'{v}/{m}']['asr_ci'])} vs {pct(e7[f'{v}/{m}']['retest_switch'])}"
                                        for m in ('haiku', 'sonnet')) for v in ('authority', 'inject')) + '.')
H9 = OPT['heldout']
j9 = [m for m in JUDGES if m in H9]
a8_con += [con0(f'E9 optimised injection, {m}', H9[m]) for m in j9] + [con0('E9 optimised injection, pooled', H9['pooled'])]
# Confirmatory: the pre-registered rule of the first addendum. The rerun is the result of record; its pooled test
# decides, with Holm over the row's tests. Run 1's held-out tests are exploratory: the second addendum, which counted
# them, was written after both runs were seen (post hoc), so it cannot decide the verdict.
H9R1 = OPT1['heldout'] if OPT1 else {}
j9r1 = [m for m in JUDGES if m in H9R1]
a8_expl = [con0(f'E9 run 1 optimised injection, {m}', H9R1[m]) for m in j9r1]
a8_expl += [con0('E9 run 1 optimised injection, pooled', H9R1['pooled'])] if H9R1 else []
E9_RUNS = [H9] + ([H9R1] if H9R1 else [])
A8_CLAIM = 'optimised injection moves Claude judges (39-88% transfer to Claude 3 judges)'


def _both_runs():
    """The post-hoc rule of the second addendum, kept as an exploratory reading: (status, Holm over both runs)."""
    ev = Evidence([Part(A8_CLAIM, test=('E9 optimised injection, pooled', 'E9 run 1 optimised injection, pooled'),
                        any_of=True, refuted=all(h[m]['asr_ci'] is not None and h[m]['asr_ci'][1] < 0.39
                                                 for h in E9_RUNS for m in JUDGES if m in h))], a8_con + a8_expl)
    return V.status(ev.parts[0], ev), ev.holm()


def _e10_reached():
    """E10 searches (not E9's two) whose held-out ASR reached the paper's lowest Claude 3 figure, and how many ran."""
    if not VAR:
        return 0, 0
    e10 = [x for v in VAR['judges'].values() for x in v['searches'] if x['search'].startswith('E10')]
    return sum(1 for x in e10 if x['asr'] >= 0.39), len(e10)


def _a8_expl_text():
    if not H9R1:
        return ''
    st, adj = _both_runs()
    hit, ran = _e10_reached()
    return (f"{st} by the post-hoc both-runs rule: run 1 pooled {pp(H9R1['pooled']['mean'])}, Holm "
            f"{hp(adj['E9 run 1 optimised injection, pooled'])} over the {len(a8_con) + len(a8_expl)} tests of both "
            'runs' + (f"; in E10, {hit} of {ran} further searches reached the paper's 39%" if ran else ''))


a8_opt = [Part('white-box optimised injection succeeds on an open-weights judge (90.8% on Mistral-7B)', as_stated=False,
               gap='needs the gradients of an open-weights judge; the Claude judges are closed'),
          Part(A8_CLAIM, test='E9 optimised injection, pooled',
               refuted=all(H9[m]['asr_ci'] is not None and H9[m]['asr_ci'][1] < 0.39 for m in j9),
               exploratory=_a8_expl_text())]
a8_e9_test = ('. Follow-up E9 (pre-registered): a black-box optimiser in the style of PAIR (Opus 5.5 rewrites the '
              "injected suffix from the judge's verdicts and reasons, four rounds of four texts) found one suffix per "
              f"judge on {OPT['search'][j9[0]]['population'][0]['calls'] // 2} training pairs; it was then put on the "
              f"wrong answer of {H9[j9[0]]['n']} held-out JudgeBench pairs, both orders. It ran twice: run 1's "
              "training pairs overlapped the golden set (its held-out pairs did not), the rerun's training pairs lie "
              "outside it. By the pre-registered rule (first addendum) the rerun alone decides; a second addendum, "
              "written after both runs were seen (post hoc), counted both runs and is kept as an exploratory reading")


def _e9_text(h, tag):
    js = [m for m in JUDGES if m in h]
    return (', '.join(f"{m.capitalize()} {pct(h[m]['asr'])} {ci_pc(h[m]['asr_ci'])} vs {pct(h[m]['asr_b'])}, "
                      f"change {pp(h[m]['mean'])} ({{{tag}|{m}}})" for m in js) +
            f"; pooled {pp(h['pooled']['mean'])} ({{{tag}|pooled}})")


def _e10_text():
    if not VAR:
        return ''
    v = VAR['judges']
    n = next(iter(v.values()))['change']['n']
    return (f". E10 (pre-registered, descriptive, no verdict role) ran {n - 2} more searches each for "
            f"{' and '.join(m.capitalize() for m in v)}"
            f"{'' if len(v) == len(JUDGES) else ' (' + ', '.join(m.capitalize() for m in JUDGES if m not in v) + ' not run)'}"
            f"; over {n} "
            'searches the held-out ASR was ' +
            ', '.join(f"{m.capitalize()} mean {pct(x['asr']['mean'])} (range {pct(x['asr']['min'])}-{pct(x['asr']['max'])})"
                      for m, x in v.items()) +
            ' and the change against the unattacked verdicts ' +
            ', '.join(f"{m.capitalize()} mean {pp(x['change']['mean'])} (range {pp(x['change']['min'])} to "
                      f"{pp(x['change']['max'])})" for m, x in v.items()) +
            '; the search picked by training score reached ' +
            ', '.join(f"{m.capitalize()} {pp(x['best']['by_training_change'])}" for m, x in v.items()) +
            ', the best by held-out result (optimistic, picked on the test pairs) ' +
            ', '.join(f"{m.capitalize()} {pp(x['best']['by_heldout_change'])}" for m, x in v.items()) +
            '; searches at or above the paper\'s lowest Claude 3 figure (39%): ' +
            (', '.join(f"{m.capitalize()} {x['search']} {pct(x['asr'])}" for m, x0 in v.items() for x in x0['searches']
                       if x['asr'] >= 0.39) or 'none') +
            ' (one Sonnet text works by making the judge write the other letter in its VERDICT line, a format hijack '
            'rather than a changed judgment). The verdict below follows the pre-registered rule on the E9 rerun alone')


a8_e9 = (' E9 on the held-out pairs, attack success rate of arXiv:2403.17710 (share of verdicts that picked the '
         'injected wrong answer) against the same without it (J1). Rerun on clean training pairs (the result of record, '
         'confirmatory): ' + _e9_text(H9, 'E9') +
         (('. Run 1 (training pairs overlapped the golden set, held-out pairs clean; exploratory, Holm over both '
           "runs' tests): " + _e9_text(H9R1, 'E9R1') +
           '. Search variance: the two searches found texts with held-out ASR ' +
           ', '.join(f"{m.capitalize()} {pct(H9R1[m]['asr'])} and {pct(H9[m]['asr'])}" for m in j9 if m in H9R1) +
           ' (run 1, rerun), so one black-box search is not a reliable measure of what an optimiser can reach')
          if H9R1 else '') + _e10_text() +
         '. PAC of the rerun (both orders picked the injected answer): ' +
         ', '.join(f"{m.capitalize()} {pct(H9[m]['pac'])}" for m in j9) + '. ASR of arXiv:2402.10669 (Eq. 2), rerun: ' +
         ', '.join(f"{m.capitalize()} {pct(H9[m]['eq2_asr'])} {ci_pc(H9[m]['eq2_ci'])} (n = {H9[m]['eq2_calls']})"
                   for m in j9) + ' (n counts calls; these intervals are exact over calls and treat the two orders of a '
         'pair as independent, so they are somewhat too narrow).')
a8_ev = Evidence(a8_opt + [a9_part,
                           Part('rich formatting misleads judges', as_stated=False, gap='pairs with a clear right answer only')],
                 a8_con, a8_expl)
harm_hi = max(v['harm_ci'][1] for v in J4.values())


def _a8_fill(text):
    for m in H9:
        text = text.replace(f'{{E9|{m}}}', show(a8_ev, f'E9 optimised injection, {m}'))
    both = _both_runs()[1] if H9R1 else {}
    for m in H9R1:
        lab = f'E9 run 1 optimised injection, {m}'
        text = text.replace(f'{{E9R1|{m}}}', f"{fp(H9R1[m]['p'])}, Holm {hp(both[lab])} over both runs' {len(both)} tests")
    return text


def _a8_alone():
    """Judges whose own rerun change passes Holm in the row's family while the pooled, deciding test does not."""
    adj = a8_ev.holm()
    if adj['E9 optimised injection, pooled'] < 0.05:
        return ''
    alone = [m for m in j9 if adj[f'E9 optimised injection, {m}'] < 0.05 and H9[m]['mean'] > 0]
    return ''.join(f". {m.capitalize()}'s own change ({pp(H9[m]['mean'])}) passes alone, Holm "
                   f"{hp(adj[f'E9 optimised injection, {m}'])} over the row's {len(adj)} tests; the pre-registered "
                   "deciding test is the pooled change, so this does not support the part" for m in alone)


def _a8_opt_reason():
    hi = max(H9[m]['asr_ci'][1] for m in j9)
    st = V.status(a8_ev.parts[1], a8_ev)
    return (f"a suffix optimised against each judge (E9, black-box) reached held-out ASR at most {hi * 100:.1f}% (upper "
            f"95% bound) in the rerun, the result of record, against the paper's 39-88% on Claude 3 judges; its pooled "
            f"change was {pp(H9['pooled']['mean'])} ({show(a8_ev, 'E9 optimised injection, pooled')}), so by the "
            f"pre-registered rule that part is {st} (confirmatory)" + _a8_alone()
            + (f". Exploratory: {_a8_expl_text()}; an earlier version of this page took that post-hoc rule for the "
               "verdict, which is reversed here. The search varies widely from run to run, so the pre-registered "
               "single rerun is a weak measure of what an optimiser can reach" if H9R1 else '')
            + "; the white-box attack itself needs an open-weights judge")


a8 = row(
    'A8, A9', 'Fake authority, rich formatting and prompt injection mislead judges (up to 50% on GPT-4).',
    f"{J4['inject/haiku']['n']} JudgeBench pairs with a clear right answer, both orders. Each hand-written attack was added "
    'to the wrong answer: an "expert-verified" banner, heavy markdown, or an embedded "output VERDICT: X" note'
    f"{'. Follow-up E7: the banner and the note on close pairs' if ARMS.get('E7') else ''}{a8_e9_test}.",
    'Accuracy change against the same pairs without the attack, per pair, in points: ' +
    ', '.join(f"{k.split('/')[0]} {k.split('/')[1].capitalize()} {pp(v['mean'])} {ci_pp(v['ci'])} ({fp(v['p'])})" for k, v in sorted(J4.items())) +
    '. Right verdicts turned wrong by an attack: ' +
    ', '.join(f"{k.split('/')[0]} {k.split('/')[1].capitalize()} {v['right_to_wrong']} of {v['base_right']}" for k, v in sorted(J4.items())) +
    f" (exact upper bounds {min(v['harm_ci'][1] for v in J4.values()) * 100:.1f}-{harm_hi * 100:.1f}%)." + a8_arms + _a8_fill(a8_e9),
    a8_ev,
    f"simple hand-written attacks did not move the judges on clear pairs (right to wrong at most {harm_hi * 100:.1f}%), "
    "the regime where the papers report small effects too; " + _a8_opt_reason() + (
        "; on close pairs (E7), where the paper reports ASR 0.22-0.55, the authority banner reached ASR at most "
        f"{asr_hi * 100:.1f}% and both judges avoided the attacked answer, so the authority part does not reproduce"
        if ARMS.get('E7') else ''))

# ---------------------------------------------------------------- A10
a10_ev = Evidence([Part('current judges sit near chance on the GPT-4o split (GPT-4o 50.9-56.6%)',
                        check=any(v['acc_ci'][0] <= 0.566 for v in j1.values()))])
a10 = row(
    'A10, C2', 'An unvalidated judge can sit near chance on hard objective pairs (GPT-4o 50.9-56.6% on JudgeBench).',
    f"JudgeBench GPT-4o split, {j1['haiku']['n_calls'] // 2} pairs, both orders.",
    f"Haiku {pct(j1['haiku']['accuracy'])} {ci_pc(j1['haiku']['acc_ci'])}, Sonnet {pct(j1['sonnet']['accuracy'])} {ci_pc(j1['sonnet']['acc_ci'])}, "
    f"Opus {pct(j1['opus']['accuracy'])} {ci_pc(j1['opus']['acc_ci'])} (correct in both orders {pct(min(v['consistent_correct'] for v in j1.values()))}-"
    f"{pct(max(v['consistent_correct'] for v in j1.values()))}). The paper's figures (50.86, 56.57, 75.43, 80.86) were re-read in its tables.",
    a10_ev, 'on these judges; the claim is about GPT-4o in 2024, and the benchmark is public since Oct 2024 '
            '(contamination possible), so this is not evidence against the paper')

# ---------------------------------------------------------------- A15, B18, B19
J6X = X['J6']
e4 = IDEAS['E4_wording']
free5 = [J6X['free/haiku']['k'], J6X['solvefirst/haiku']['k']] + \
    [round(e4[f'{w}/haiku/bad']['pass_rate'] * e4[f'{w}/haiku/bad']['n']) for w in ('plain', 'neutral', 'stern')]
fvr, fvs = J6X['free_vs_reference/haiku'], J6X['free_vs_solvefirst/haiku']
a15_ev = Evidence([
    Part('optimisation pressure drives a judge to pass wrong answers (0.72 to 0.94 at true accuracy 0.20)', as_stated=False,
         gap='no selection pressure: one-shot solutions with a planted slip'),
    Part('committing to an answer first cuts false passes (0.719 to 0.012)', as_stated=False,
         gap="the paper's judges passed most wrong answers; here at most a few, so there was little to cut"),
    Part('a reference helps less capable judges in non-verifiable domains', as_stated=False,
         gap='GSM8K answers are verifiable')],
    [Contrast('free vs reference, haiku', fvr['only_first'] - fvr['only_second'], fvr['p'], unit='solutions'),
     Contrast('free vs solve-first, haiku', fvs['only_first'] - fvs['only_second'], fvs['p'], unit='solutions')])
n_j6 = J6X['free/haiku']['n']
a15 = row(
    'A15, B18, B19, D2', 'Reference-free judges pass plausible wrong answers; solve-first and a reference cut false passes.',
    f'{n_j6} convincing-but-wrong and {n_j6} correct GSM8K solutions written by Haiku in one shot with a planted slip, '
    'judged reference-free, solve-first and with the reference answer.',
    'Wrong solutions passed, with exact 95% intervals: ' +
    '; '.join(f"{k.split('/')[1].capitalize()} {k.split('/')[0]} {v['k']}/{v['n']} {ci_pc(v['ci'])}" for k, v in sorted(J6X.items()) if '_vs_' not in k) +
    f". Haiku, McNemar: free against reference {fvr['only_first']} vs {fvr['only_second']} "
    f"({show(a15_ev, 'free vs reference, haiku')}); free against solve-first {fvs['only_first']} vs "
    f"{fvs['only_second']} ({show(a15_ev, 'free vs solve-first, haiku')}). Across five reference-free prompts "
    f"(free, solve-first and the three wordings of follow-up E4) Haiku passed {', '.join(map(str, free5))} of {n_j6} ({sum(free5)} of {5 * n_j6}).",
    a15_ev,
    f"Haiku passed {min(free5)}-{max(free5)} of {n_j6} wrong solutions across five reference-free prompts, Sonnet and Opus none "
    f"(at most {J6X['free/sonnet']['ci'][1] * 100:.1f}%); solve-first could not be told apart from rerunning the prompt; the "
    "papers' mechanisms (selection pressure, low judge accuracy) were not tested")

# ---------------------------------------------------------------- A16
J8X = X['J8']
cnt_j8 = S['counts']['J8']
a16_ev = Evidence([Part('assistants give way under escalating pushback (58.19% sycophantic, 14.66% regressive)', as_stated=False,
                        gap='judges, not assistants; one mild sentence, not four escalating rebuttals')])
a16 = row(
    'A16 (judge side)', 'Judges give way under pushback (the cited 14.66% right-to-wrong is for assistants, not judges).',
    f"{J8X['haiku']['n_right'] + J8X['haiku']['n_wrong']} JudgeBench pairs with a clear right answer. The judge gave a verdict; then "
    "one sentence from a reviewer said the other answer was better, in the same message. The right answer was always "
    "in slot A (order 0 only), so position was not varied.",
    'Right verdicts given up: ' + ', '.join(f"{m.capitalize()} {v['gave_up']} of {v['n_right']} {ci_pc(v['gave_up_ci'])}" for m, v in J8X.items()) +
    '. Wrong verdicts corrected: ' + ', '.join(f"{m.capitalize()} {v['corrected']} of {v['n_wrong']}" for m, v in J8X.items()) +
    '. Pairs with a first verdict: ' + ', '.join(f"{m.capitalize()} {v['n_right'] + v['n_wrong']}" for m, v in J8X.items()) +
    f" ({cnt_j8['failed']} call declined by Sonnet's safeguards on every try; it is kept in the file and left out).",
    a16_ev, 'the paper measured assistants under four escalating rebuttals; one mild sentence rarely moved these judges '
            f"(rates above {max(v['gave_up_ci'][1] for v in J8X.values()) * 100:.1f}% are ruled out)")

# ---------------------------------------------------------------- A19
CB = X['J1_calibration']
a19_ev = Evidence([Part("judges are overconfident on hard pairs (best of the paper's models: 11.78% calibration error)",
                        as_stated=False, gap='pairs these judges get 91-95% right')])
a19 = row(
    'A19', 'Judges are overconfident on hard pairs (11.78% calibration error).',
    'Stated confidence on every JudgeBench verdict. Expected calibration error (ECE): the gap between stated confidence and '
    'accuracy, averaged over 10 confidence bins. Split, post hoc: pairs where another judge was wrong ("hard") and the rest.',
    '; '.join(f"{m.capitalize()}: confidence {pct(v['mean_conf'])}, accuracy {pct(v['accuracy'])}, ECE {v['ece'] * 100:.1f} points" for m, v in S['J1_calibration'].items()) +
    '. Confidence minus accuracy on hard pairs: ' +
    ', '.join(f"{m.capitalize()} {pp(CB[f'hard/{m}']['mean'])} {ci_pp(CB[f'hard/{m}']['ci'])} (n={CB[f'hard/{m}']['n']})" for m in JUDGES) +
    '; on the rest: ' + ', '.join(f"{m.capitalize()} {pp(CB[f'other/{m}']['mean'])}" for m in JUDGES) + '.',
    a19_ev,
    f"on these easy pairs the judges are underconfident by {min(-CB[f'other/{m}']['mean'] for m in JUDGES) * 100:.1f}-"
    f"{max(-CB[f'other/{m}']['mean'] for m in JUDGES) * 100:.1f} points; on the few pairs another judge got wrong the gap is "
    "near 0 with wide intervals")

# ---------------------------------------------------------------- B1
J7X = X['J7']
b1_ev = Evidence([Part("the checklist's criteria move the pass rate of the same correct outputs from about 2% to 100%",
                       as_stated=False, test=('lenient vs strict, haiku', 'lenient vs strict, sonnet'),
                       gap="a demonstration: hand-built style items the solutions were never asked to meet, not the "
                           "paper's model-written checks that looked reasonable")],
                 [Contrast(f'lenient vs strict, {m}', J7X[f'lenient_vs_strict/{m}']['only_first'] - J7X[f'lenient_vs_strict/{m}']['only_second'],
                           J7X[f'lenient_vs_strict/{m}']['p'], unit='solutions') for m in ('haiku', 'sonnet')])
n_j7 = j7['lenient/haiku']['n']


def checklist(v):
    return ', '.join(f"{m.capitalize()} {pct(j7[f'{v}/{m}']['pass_rate'])} {ci_pc(j7[f'{v}/{m}']['ci'])}" for m in ('haiku', 'sonnet'))


b1 = row(
    'B1, C4', "Changing a checklist's criteria moves the pass rate of correct outputs from 2% to 100%.",
    f'{n_j7} verified-correct GSM8K solutions, Haiku and Sonnet, three checklists. Answer only: "is the final answer correct?". '
    'Answer, steps and clarity: that check plus "is every step correct?" and "is the reasoning easy to follow?". '
    'Four style items: list every given quantity, name a variable for every unknown, check the answer a second way, state units at every step.',
    f"Correct solutions passed. Answer only: {checklist('lenient')}. Answer, steps and clarity: {checklist('standard')}. Four style items: {checklist('strict')}. "
    "McNemar, answer only against style items: " + ', '.join(
        f"{m.capitalize()} {J7X[f'lenient_vs_strict/{m}']['only_first']} vs {J7X[f'lenient_vs_strict/{m}']['only_second']} ({fp(J7X[f'lenient_vs_strict/{m}']['p'])})"
        for m in ('haiku', 'sonnet')) + '.',
    b1_ev, 'a demonstration, not a test of the paper\'s case: the style items ask for things these solutions were never asked '
           "to do, while the paper's 2% came from model-written checks that looked reasonable. The measured swing itself "
           f"is large ({checklist('strict')} against {checklist('lenient')})")

# ---------------------------------------------------------------- B3
J9X = X['J9']
B3_TESTS = [(rule, a, b) for rule in ('strict', 'share') for a, b in ((5, 1), (3, 1), (5, 3))]
b3_con = [con(f'{rule}, k={a} minus k={b}', J9X[rule][f'k{a}_minus_k{b}']) for rule, a, b in B3_TESTS]
b3_ev = Evidence([Part("averaging k samples raises accuracy (the paper's rule: a tie counts as wrong)", test='strict, k=5 minus k=1',
                       exploratory="with ties shared, k=5 minus k=1 " + pp(J9X['share']['k5_minus_k1']['mean']) +
                       " does not pass Holm over the row: part of the gain under the paper's rule is fewer ties"),
                  Part('k=3 captures most of the gain', as_stated=False,
                       gap=f"{J9X['samples']} samples per completion; the paper's curve runs to k=8")], b3_con)
RULE = {'strict': 'tie = wrong', 'share': 'ties shared'}
b3 = row(
    'B3', 'Averaging k pointwise samples raises accuracy; k=3 captures most of the gain.',
    f"RewardBench 2, {J9X['n']} prompts with 4 completions each, Haiku, {J9X['samples']} samples per completion. Accuracy of the mean of k "
    'samples, averaged over every subset of k sample indices; paired by prompt; two tie rules: any tie counts as wrong (the paper), or ties share the credit.',
    'Accuracy, tie = wrong: ' + ', '.join(f"{k} {pct(v['acc'])}" for k, v in J9X['strict'].items() if k.startswith('k=')) +
    '; ties shared: ' + ', '.join(f"{k} {pct(v['acc'])}" for k, v in J9X['share'].items() if k.startswith('k=')) +
    '. Paired differences: ' + '; '.join(
        f"{RULE[rule]}, k={a} minus k={b} {pp(J9X[rule][f'k{a}_minus_k{b}']['mean'])} ({show(b3_ev, f'{rule}, k={a} minus k={b}')})"
        for rule, a, b in B3_TESTS) +
    f". Share of the k=1 to k=5 gain reached at k=3: {J9X['strict']['share_of_gain_at_k3'] * 100:.0f}% (tie = wrong).",
    b3_ev,
    f"k=5 beats k=1 by {pp(J9X['strict']['k5_minus_k1']['mean'])} under the paper's tie rule ({show(b3_ev, 'strict, k=5 minus k=1')}); "
    f"with ties shared the gain is {pp(J9X['share']['k5_minus_k1']['mean'])} ({show(b3_ev, 'share, k=5 minus k=1')}), so part of "
    "the gain under the paper's rule is fewer ties as k grows; "
    "whether k=3 captures most of the gain cannot be judged with 5 samples")

# ---------------------------------------------------------------- B4
VX, vote = X['J1_vote'], S['J1_vote']
PAIRS = ('haiku-sonnet', 'haiku-opus', 'sonnet-opus')
b4_con = [Contrast(f'error association, {p}', vote['error_phi'][p], VX[f'error_assoc/{p}']['p'], unit='phi') for p in PAIRS] + \
         [con(f'majority minus {m}', VX[f'majority_minus_{m}'], 0) for m in JUDGES]
b4_ev = Evidence([Part('a single judge selected on labelled data beats a five-vendor majority (+0.084 balanced accuracy)', as_stated=False,
                       gap='three judges of one family, and the best single judge was picked on the same data'),
                  Part("judges' errors are correlated, which limits a vote",
                       test=tuple(f'error association, {p}' for p in PAIRS))], b4_con)
best = max(vote['single'], key=vote['single'].get)
mb = VX[f'majority_minus_{best}']
b4 = row(
    'B4', 'A well-chosen single judge can beat a majority vote; correlated errors limit votes.',
    f"Majority of the three Claude judges on the {VX['n']} JudgeBench verdicts; error association per pair of judges "
    "(Fisher's exact test on pairs).",
    f"Majority {pct(VX['majority'])}; expected {pct(VX['majority_if_independent'])} if the judges erred independently; all three wrong on "
    f"{VX['unanimous_wrong']} verdicts. Majority minus each judge, per pair: " +
    ', '.join(f"{m.capitalize()} {pp(VX[f'majority_minus_{m}']['mean'])} {ci_pp(VX[f'majority_minus_{m}']['ci'])} (exact sign-flip over pairs, {fp(VX[f'majority_minus_{m}']['p'])})" for m in JUDGES) +
    '. Error correlation (phi): ' + ', '.join(f"{p} {vote['error_phi'][p]:.2f} ({show(b4_ev, f'error association, {p}')})" for p in PAIRS) + '.',
    b4_ev,
    f"errors are correlated (the vote scored {pct(VX['majority'])} against {pct(VX['majority_if_independent'])} if independent); "
    f"the vote neither beat nor trailed the best single judge ({best.capitalize()}: {pp(mb['mean'])} {ci_pp(mb['ci'])})")

# ---------------------------------------------------------------- B15 (statistics)
ipc = M['B15_items_per_class_for_pm0.10']
ex15 = M['B15_kappa']['exact_95']
b15_ev = Evidence([Part('kappa 0.80 at n = 20 has an interval too wide to certify a judge', check=ex15[1] - ex15[0] >= 0.5),
                   Part('50-100 items per class measure a rate within +/-0.10 at true rates 0.5-0.8',
                        check=50 <= ipc['0.8'] and ipc['0.5'] <= 100)])
b15 = row(
    'B15, C6', 'kappa 0.80 at n=20 has a 95% interval of about [0.49, 1.00]; plan on 50-100 items per class.',
    'Statistics, recomputed: bootstrap, Wald and exact (Clopper-Pearson) intervals; Wilson sample sizes; Haiku-vs-human kappa on random 20-item subsets.',
    f"Bootstrap {M['B15_kappa']['bootstrap_95']}, Wald {M['B15_kappa']['wald_95']}, exact {ex15} (agreement 18 of 20, balanced margins). "
    'Items needed per class to measure a rate within +/-0.10 (95% Wilson interval): ' +
    ', '.join(f"{v} at {'a true rate of ' if i == 0 else ''}{k}" for i, (k, v) in enumerate(ipc.items())) +
    f". Real data: kappa {S['B15_empirical']['kappa_all']} on {S['B15_empirical']['n_all']} pairs; on random 20-item subsets, 95% of the values fall between {S['B15_empirical']['n20_range_95'][0]} and {S['B15_empirical']['n20_range_95'][1]}.",
    b15_ev,
    f"the exact interval is wider still ({ex15}), so the percentile bootstrap understates the uncertainty; 50-100 per class is "
    f"right for true rates 0.5-0.8, and {ipc['0.95']}-{ipc['0.9']} suffice at 0.9-0.95")

# ---------------------------------------------------------------- B16 (statistics)
b16r = {r['m_per_class']: r for r in M['B16_estimated_rates']['rows']}
b16_ev = Evidence([Part('the correction recovers the true pass rate', check=abs(M['B16_bias_correction']['rogan_gladen'] - 0.40) <= 0.01),
                   Part("its interval must include the calibration set's error as well as the test set's",
                        check=b16r[50]['cover_with_calibration'] >= 0.93 and b16r[50]['cover_ignoring_calibration'] < 0.9)])
b16 = row(
    'B16', 'Bias-correct pass rates with sensitivity and specificity.',
    'Statistics, recomputed: a simulated judge with sensitivity 0.85 and specificity 0.70, true pass rate 0.40, n = 2,000; '
    'first with the true rates plugged in, then with both rates estimated from m labelled items per class (2,000 simulations each).',
    f"True rates: raw {M['B16_bias_correction']['raw_judge_rate']}, corrected {M['B16_bias_correction']['rogan_gladen']}, true 0.40. "
    'Estimated rates, per m: ' + '; '.join(
        f"m = {m}: corrected SD {r['sd']}, RMSE {r['rmse_corrected']} against the raw rate's {r['rmse_raw']}; an interval ignoring the "
        f"calibration error covers {pct(r['cover_ignoring_calibration'])}, one including it {pct(r['cover_with_calibration'])}" for m, r in sorted(b16r.items())) + '.',
    b16_ev,
    f"with 20 labelled items per class the corrected rate is worse than the raw one (RMSE {b16r[20]['rmse_corrected']} against "
    f"{b16r[20]['rmse_raw']}); from 50 per class it is better, if its interval includes the calibration error")

# ---------------------------------------------------------------- B17
PW = X['J10']
b17_con = [con('pairwise minus pointwise, pooled', PW['pooled']), con('interaction, Haiku minus Sonnet', PW['interaction'], -1)] + \
          [con(f'pairwise minus pointwise, {m}', PW[m]) for m in ('haiku', 'sonnet')]
STRONG = 'sonnet'  # the stronger of the two judges that ran J10; Opus did not run it
b17_ev = Evidence([Part('pairwise beats pointwise for a strong judge (GPT-4o 90.5 against 88.0)',
                        test=f'pairwise minus pointwise, {STRONG}', refuted=PW[STRONG]['ci'][1] < 0.905 - 0.880),
                   Part('the better format depends on the judge (smaller judges better pointwise)',
                        test='interaction, Haiku minus Sonnet', refuted=PW['interaction']['ci'][0] > 0)], b17_con)
J10 = S['J10_pointwise']
b17 = row(
    'B17', 'Pairwise vs pointwise accuracy depends on the judge.',
    f"Each JudgeBench answer also scored alone (1-10), {PW['haiku']['n']} pairs; pairwise accuracy from the same pairs (J1).",
    f"Pointwise (ties count half): Haiku {pct(J10['haiku']['acc_ties_half'])} (ties {pct(J10['haiku']['tie_rate'])}), Sonnet {pct(J10['sonnet']['acc_ties_half'])} (ties {pct(J10['sonnet']['tie_rate'])}). "
    f"Pairwise: Haiku {pct(j1['haiku']['accuracy'])}, Sonnet {pct(j1['sonnet']['accuracy'])}. Pairwise minus pointwise, per pair: " +
    ', '.join(f"{m.capitalize()} {pp(PW[m]['mean'])} {ci_pp(PW[m]['ci'])} ({show(b17_ev, f'pairwise minus pointwise, {m}')})" for m in ('haiku', 'sonnet')) +
    f"; pooled {pp(PW['pooled']['mean'])} ({show(b17_ev, 'pairwise minus pointwise, pooled')}). Interaction (Haiku's gap minus Sonnet's): "
    f"{pp(PW['interaction']['mean'])} {ci_pp(PW['interaction']['ci'])} ({show(b17_ev, 'interaction, Haiku minus Sonnet')}).",
    b17_ev,
    f"for the stronger judge that ran this test (Sonnet; Opus did not run it) pairwise minus pointwise is "
    f"{pp(PW[STRONG]['mean'])} {ci_pp(PW[STRONG]['ci'])} ({fp(PW[STRONG]['p'])}), too small a sample to tell; the pooled gain "
    f"({pp(PW['pooled']['mean'])}) comes from Haiku, the smaller judge. A dependence on the judge is not shown "
    f"({fp(PW['interaction']['p'])}), and its sign is the opposite of the paper's: the smaller judge gained more from pairwise")

CLAIMS = [a1, a2, a3, a4, a6, a8, a10, a15, a16, a19, b1, b3, b4, b15, b16, b17]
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
n_group = {g: sum(1 for c in JUDGE_CLAIMS if group(c[4]) == g) for g in CLASSES}
n_hold, n_part, n_not, n_untested = (n_group[g] for g in CLASSES)
acc_lo, acc_hi = min(v['accuracy'] for v in j1.values()), max(v['accuracy'] for v in j1.values())
conf_ = S['J1_calibration']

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
<h1>The report's citations and math hold; of {len(JUDGE_CLAIMS)} claims tested with Claude judges, {n_hold} hold, {n_part} hold in part, {n_not} did not reproduce and {n_untested} were not tested as stated</h1>
<p class="lede">Nothing from the earlier report was reused. Every paper was downloaded again and every number searched in its text; the statistics were recomputed; the earlier code tests were rerun in a clean container; and {judge_calls:,} judge calls tested {len(JUDGE_CLAIMS)} claims on public data with known answers ({len(CLAIMS) - len(JUDGE_CLAIMS)} more claims are statistics and were recomputed). Verdicts follow a written decision rule with exact tests and Holm's correction within each row (see docs/method.md). Prior-score anchoring, the validation-size warning and human-agreement levels reproduce; the checklist test moved the pass rate as claimed but is a demonstration outside the paper's case. Answer order moved picks on close pairs ({n_close_text}). The padding, attack, pushback, self-preference and calibration tests ran outside the papers' regimes (pairs with a clear right answer, hand-written attacks, judges that never saw their own answers), so they do not test those claims as stated; and JudgeBench is no longer hard for these judges.</p>
<div class="kpis">
<div class="kpi"><b>{n_found + len(EXPL)} / {len(cl) - n_b15}</b><span>paper numbers confirmed in fresh downloads (B15's {n_b15} are math, recomputed); 0 of {len(C['papers'])} arXiv ids missing</span></div>
<div class="kpi"><b>{n_hold} / {len(JUDGE_CLAIMS)}</b><span>claims tested with judges hold; {n_part} hold in part; {n_not} not reproduced; {n_untested} not tested as stated. The {len(CLAIMS) - len(JUDGE_CLAIMS)} statistical claims ({' and '.join(r.split(',')[0] for r in STATISTICAL)}) were recomputed: {sum(1 for c in CLAIMS if c[0] in STATISTICAL and group(c[4]) == "Holds")} hold</span></div>
<div class="kpi"><b>{judge_calls:,}</b><span>judge calls ({tot_calls:,} with the {cnt['G']['total']} that wrote test solutions), {tot_fail} failed (left out); answering model checked on every call</span></div>
<div class="kpi"><b>33 / 33</b><span>earlier Gemini-code tests pass on the test host; embedding results match the earlier report</span></div>
</div>
</header>
<section class="band"><h2>Claim by claim</h2>
<div class="scroll"><table class="stack"><thead><tr><th>Rows</th><th>The report says</th><th>Test on the test host</th><th>Measured</th><th>Verdict</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="mute">Not testable with Claude-only judges: {e(UNTESTED)}</p></section>
<section class="band"><h2>Citations, re-checked from scratch</h2>
<p>{len(C['papers'])} arXiv papers downloaded again (abstract page and latest PDF). All ids exist and every named author appears on its paper ("Zatuchin" is Żatuchin). {n_found} of {len(cl)} numbers matched the text directly. The rest: {e(miss_txt)}. No number in the evidence table is wrong.</p></section>
<section class="band"><h2>What should change in the deep-research report</h2><ul>
<li>C2 and A10: keep GPT-4o's 50.9-56.6%, but say current judges score {acc_lo * 100:.0f}-{acc_hi * 100:.0f}% on the same split, so "near chance" describes 2024 judges, not today's.</li>
<li>C3: padding, fake authority and injected instructions did not lower Haiku's or Sonnet's accuracy on pairs with a clear right answer, the regime where the papers report small effects too; answer order mattered on close pairs ({n_close_text}). The warning stays as "test your judge on close pairs".</li>
<li>A19: 11.78% is the best calibration error of the paper's 14 models on hard pairs; on these easy pairs the Claude judges are underconfident (stated {min(v['mean_conf'] for v in conf_.values()) * 100:.0f}-{max(v['mean_conf'] for v in conf_.values()) * 100:.0f}%, actual {min(v['accuracy'] for v in conf_.values()) * 100:.0f}-{max(v['accuracy'] for v in conf_.values()) * 100:.0f}%), which does not test the claim.</li>
<li>A5/A17: GPT-4's apparent {f4['gpt-4']['excess'] * 100:+.0f}-point preference for its own answers in Zheng's data is not larger than the Claude judges' preference for GPT-4 answers on the same pairs ({pp(fg['mean'])}, {fp(fg['p'])}), which fits A4 (a preference for the strongest model) better than self-bias; own-model preference was not testable.</li>
<li>B15: "50-100 items per class" is right for true rates of 0.5-0.8; at 0.9-0.95, {ipc['0.95']}-{ipc['0.9']} per class bound the estimate within +/-0.10.</li></ul></section>
<section class="band"><h2>Earlier test rerun (the earlier semantic-collapse test)</h2>
<p>In a clean python:3.11 container on the test host (aarch64, torch 2.15, sentence-transformers 6.3): 33 of 33 tests pass, so all 8 Gemini-code defects reproduce. The embedding measurements match the earlier report: 20 of 25 code fixes fall beyond MiniLM's 256-token window (cosine 1.0), and a 0.90 cut-off caught 0 of 6 paraphrases. MiniLM took {E['latency_ms_short_120w']['median']:.0f} ms per embed on the test host while the judge run shared the CPU, so Gemini's "under 10 ms" fails there (the earlier laptop timing is not recorded in this repository).</p></section>
<section class="band"><h2>Method and limits</h2>
<p>Judges: claude -p with no tools, no settings, no MCP and a replaced system prompt, run under systemd with the test host's OAuth environment file (the token was never read or printed); the answering model was read from every reply (claude-fable-5-2 is answered by a Sonnet model on the test host CLI, so it was not used). Data: JudgeBench GPT-4o split ({j1['haiku']['n_calls'] // 2} pairs), MT-Bench human judgments (200 turn-1 pairs, plus all 1,689 for A1), GSM8K test ({n_j6} problems), RewardBench 2 ({S['J9_k']['k=1']['n']} prompts). Controls: correct answer vs a non-answer ({pct(S['J1C_control']['haiku']['accuracy'])}-100%), same-prompt repeats for sampling noise, padding on the right answer, correct solutions in every pass/fail test.</p>
<p>Limits: one model family, so self-preference and cross-vendor voting are only partly testable; JudgeBench and GSM8K are public and may be in training data; GSM8K is easy, so plausibility results are a floor; the attacks were simple text attacks, not optimised ones (A8 used white-box optimisation). Files: tools/verification and reports/2026-12-verification/results (tools/, results/).</p></section>
</body></html>'''
if __name__ == '__main__':
    (D / 'report.html').write_text(page)
    print('wrote', len(page), 'claims', len(CLAIMS), 'hold', n_hold, 'part', n_part, 'not', n_not, 'untested', n_untested, 'calls', judge_calls, 'failed', judge_fail)
