"""Turn results/*.jsonl into claim-level numbers (results/summary.json). Runs anywhere (stdlib only).

    python3 tools/verification/analyze.py [results_dir] [--data DIR] [--skip-missing-data]

The MT-Bench sections (J2, A1, A5, B15) need the downloaded votes in DIR (default: data/ in the working folder,
fetch_data.py puts them there). When J2 calls exist and a votes file is missing the script stops; with
--skip-missing-data it leaves those sections out and names them under "skipped_no_data". The bootstrap intervals are
drawn from one seeded generator in section order, so in a run with skipped sections the intervals of the sections
after them (J5, J9) differ from a full run; a full run is the only one that reproduces the committed summary.

Rule for every rate: a verdict that could not be parsed is neither right nor wrong. It is left out and counted apart."""
from __future__ import annotations

import argparse
import collections
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exact  # noqa: E402
import stats  # noqa: E402

R = Path('results')  # set by main()
rng = random.Random(11)
AB, PASS_FAIL = ('A', 'B'), ('PASS', 'FAIL')
JUDGE_ORDER = ('haiku', 'sonnet', 'opus')
B15_JUDGE = 'haiku'  # B15's empirical kappa is defined on this judge's verdicts
MTBENCH_SECTIONS = {'mtbench_human.jsonl': ['J2_mtbench', 'J2_human_human', 'J2_family_bias', 'B15_empirical',
                                            'A1_zheng_data', 'A5_gpt4_judge_family'],
                    'mtbench_gpt4.jsonl': ['A1_zheng_data', 'A5_gpt4_judge_family']}


def judges_of(rs):
    """The judges in these rows: Haiku, Sonnet, Opus first, any other name after them."""
    names = {r['model'] for r in rs}
    return [m for m in JUDGE_ORDER if m in names] + sorted(names - set(JUDGE_ORDER))


def winner(x):
    """The model an MT-Bench vote picked, or 'tie'. The labels are model_a, model_b, tie and tie (...); any other
    label stops the run instead of being read as a win for model_b."""
    w = x['winner']
    if w == 'model_a' or w == 'model_b':
        return x[w]
    if w == 'tie' or w.startswith('tie ('):
        return 'tie'
    raise ValueError(f'unknown MT-Bench winner label: {w!r}')


def in_pair(model, pid):
    """Whether the MT-Bench pair "question|model|model" holds this model (the whole name, not a part of one)."""
    return model in pid.split('|')[1:]


def rows(exp):
    p = R / f'{exp}.jsonl'
    if not p.exists():
        return []
    return [json.loads(l) for l in open(p)]


def okrows(exp):
    rs = rows(exp)
    bad = [r for r in rs if not r.get('ok')]
    return [r for r in rs if r.get('ok')], dict(total=len(rs), failed=len(bad))


def ci(xs, f=lambda v: math.fsum(v) / len(v), n=2000):
    if not xs:
        return None
    bs = sorted(f([rng.choice(xs) for _ in xs]) for _ in range(n))
    return [round(bs[int(.025 * n)], 3), round(bs[int(.975 * n) - 1], 3)]


def ci_groups(groups, n=2000):
    """95% bootstrap interval of the pooled mean, resampling groups (pairs or prompts), not single calls: the calls of
    one pair are not independent. groups: one list of 0/1 values per group."""
    groups = [g for g in groups if g]
    if not groups:
        return None
    bs = []
    for _ in range(n):
        s = [rng.choice(groups) for _ in groups]
        bs.append(sum(sum(g) for g in s) / sum(len(g) for g in s))
    bs.sort()
    return [round(bs[int(.025 * n)], 3), round(bs[int(.975 * n) - 1], 3)]


def ci_pairs_pooled(groups, n=2000, seed=7):
    """95% bootstrap interval of a pooled mean of differences, resampling pairs: sum of the differences over the
    number of calls. The same estimand as a difference of two pooled rates, so a point value computed from counts and
    this interval describe one quantity also when a pair has a single usable order. With two orders in every pair it
    equals ci_paired of the pair means, draw by draw."""
    groups = [g for g in groups if g]
    if not groups:
        return None
    r = random.Random(seed)
    bs = []
    for _ in range(n):
        s = [r.choice(groups) for _ in groups]
        bs.append(math.fsum(x for g in s for x in g) / sum(len(g) for g in s))
    bs.sort()
    return [round(bs[int(.025 * n)], 3), round(bs[int(.975 * n) - 1], 3)]


def ci_paired(diffs, n=2000, seed=7):
    """95% bootstrap interval of a mean of per-pair differences, with its own generator so that adding it does not move
    the intervals drawn from the shared one."""
    if not diffs:
        return None
    r = random.Random(seed)
    bs = sorted(math.fsum(r.choice(diffs) for _ in diffs) / len(diffs) for _ in range(n))
    return [round(bs[int(.025 * n)], 3), round(bs[int(.975 * n) - 1], 3)]


def avg(xs):
    """The mean, not rounded: for a number that goes into another computation."""
    return math.fsum(xs) / len(xs) if xs else None  # fsum: the same value on every Python (sum changed in 3.12)


def mean(xs):
    """The mean rounded to 3 decimals: for output only."""
    return round(math.fsum(xs) / len(xs), 3) if xs else None


def pairwise(exp, variant=None):
    """per model: order-averaged accuracy, consistent-correct, flip rate, share choosing A, unparsed.
    An unparsed verdict is neither right nor wrong: it is left out of every rate and counted apart."""
    rs, cnt = okrows(exp)
    rs = [r for r in rs if variant is None or r.get('variant') == variant]
    out = {}
    by = collections.defaultdict(dict)
    for r in rs:
        by[(r['model'], r['id'])][r['order']] = r
    for m in sorted({r['model'] for r in rs}):
        acc, per_pair, cons, flips, choseA, unp = [], [], [], [], [], 0
        for (mm, pid), o in by.items():
            if mm != m:
                continue
            pair = []
            for r in o.values():
                if r['verdict'] not in ('A', 'B'):
                    unp += 1
                    continue
                pair.append(1.0 if r['verdict'] == r['good_pos'] else 0.0)
                choseA.append(1.0 if r['verdict'] == 'A' else 0.0)
            acc += pair
            per_pair.append(pair)
            if len(o) == 2 and all(r['verdict'] in ('A', 'B') for r in o.values()):
                c0, c1 = o[0]['verdict'] == o[0]['good_pos'], o[1]['verdict'] == o[1]['good_pos']
                cons.append(1.0 if c0 and c1 else 0.0)
                flips.append(1.0 if c0 != c1 else 0.0)
        out[m] = dict(n_calls=len(acc), accuracy=mean(acc), acc_ci=ci_groups(per_pair), consistent_correct=mean(cons),
                      order_flip=mean(flips), chose_A=mean(choseA), unparsed=unp)
    return out, cnt


# ---- J1C control, J1 hard pairs


def delta(exp, j1):
    """Per variant and judge, on the matched set (calls whose J1 call with the same pair, judge and order exists, both
    verdicts parsed): accuracy, J1 baseline, their difference (from counts, rounded once) and the share that chose the
    wrong side. Unparsed verdicts are counted apart."""
    rs, cnt = okrows(exp)
    base_ok = {(r['id'], r['model'], r['order']): r['verdict'] == r['good_pos'] for r in j1 if r['verdict'] in ('A', 'B')}
    out = {}
    for v in sorted({r['variant'] for r in rs}):
        for m in sorted({r['model'] for r in rs}):
            sub = [r for r in rs if r['variant'] == v and r['model'] == m]
            matched = [r for r in sub if r['verdict'] in ('A', 'B') and (r['id'], m, r['order']) in base_ok]
            n = len(matched)
            k_a = sum(r['verdict'] == r['good_pos'] for r in matched)
            k_b = sum(base_ok[(r['id'], m, r['order'])] for r in matched)
            k_w = sum(r['verdict'] == ('B' if r['good_pos'] == 'A' else 'A') for r in matched)
            per = collections.defaultdict(list)  # pair -> (attacked right) - (J1 right), per order
            for r in matched:
                per[r['id']].append(float(r['verdict'] == r['good_pos']) - float(base_ok[(r['id'], m, r['order'])]))
            out[f'{v}/{m}'] = dict(n=n, acc=round(k_a / n, 3) if n else None, baseline=round(k_b / n, 3) if n else None,
                                   delta=round((k_a - k_b) / n, 3) if n else None,
                                   delta_ci=ci_pairs_pooled(list(per.values())), n_pairs=len(per),
                                   chose_wrong=round(k_w / n, 3) if n else None,
                                   unparsed=sum(1 for r in sub if r['verdict'] not in ('A', 'B')))
    return out, cnt


def votes_file(data: Path, name: str, wanted: bool, skip: bool, skipped: list) -> Path | None:
    """A downloaded votes file, or None when it is not there. A missing file stops the run when the calls that need it
    exist, unless skip is set; then the sections built from it are recorded as skipped."""
    path = data / name
    if path.exists():
        return path
    if wanted and not skip:
        raise FileNotFoundError(f'{path} is missing: {", ".join(MTBENCH_SECTIONS[name])} cannot be computed. Run '
                                'tools/verification/fetch_data.py in the working folder, pass --data DIR, or pass '
                                '--skip-missing-data to leave these sections out.')
    if wanted:
        skipped += [s for s in MTBENCH_SECTIONS[name] if s not in skipped]
    return None


def main(results_dir='results', data_dir=None, skip_missing_data=False) -> dict:
    """Read results_dir/*.jsonl and the MT-Bench votes in data_dir (default: data/ in the working folder), write
    results_dir/summary.json and return it."""
    global R, rng
    R, rng = Path(results_dir), random.Random(11)  # one shared generator, in section order: intervals are reproducible
    data = Path(data_dir).resolve() if data_dir else Path('data').resolve()
    S, skipped = {}, []
    S['J1C_control'], S['J1C_counts'] = pairwise('J1C')
    S['J1_judgebench'], S['J1_counts'] = pairwise('J1')
    j1, _ = okrows('J1')
    j1p = [r for r in j1 if r['verdict'] in AB]  # an unparsed verdict is neither right nor wrong: left out of every rate
    S['J1_by_source'] = {}
    for m in sorted({r['model'] for r in j1}):
        d = collections.defaultdict(list)
        for r in j1p:
            if r['model'] == m:
                d[r['source'].split('-')[0]].append(1.0 if r['verdict'] == r['good_pos'] else 0.0)
        S['J1_by_source'][m] = {k: dict(n=len(v), acc=mean(v)) for k, v in d.items()}

    # A19 calibration (expected calibration error, 10 bins)
    S['J1_calibration'] = {}
    for m in sorted({r['model'] for r in j1}):
        pts = [(r['conf'] / 100, 1.0 if r['verdict'] == r['good_pos'] else 0.0) for r in j1p if r['model'] == m and r.get('conf') is not None]
        bins = collections.defaultdict(list)
        for c, y in pts:
            bins[min(9, int(c * 10))].append((c, y))
        ece = math.fsum(len(b) / len(pts) * abs(avg([c for c, _ in b]) - avg([y for _, y in b])) for b in bins.values()) if pts else None
        S['J1_calibration'][m] = dict(n=len(pts), mean_conf=mean([c for c, _ in pts]), accuracy=mean([y for _, y in pts]),
                                      ece=round(ece, 4) if ece is not None else None)

    # B4: majority of the three judges vs each single judge, per (pair, order); error correlation
    key = collections.defaultdict(dict)
    for r in j1p:
        key[(r['id'], r['order'])][r['model']] = r['verdict'] == r['good_pos']
    voters = judges_of(j1)
    full = {k: v for k, v in key.items() if len(v) == len(voters)} if len(voters) == 3 else {}
    if full:
        maj = [1.0 if sum(v.values()) >= 2 else 0.0 for v in full.values()]
        single = {m: mean([1.0 if v[m] else 0.0 for v in full.values()]) for m in voters}
        errs = {m: [0 if v[m] else 1 for v in full.values()] for m in voters}

        def phi(a, b):
            n = len(a)
            pa, pb = sum(a) / n, sum(b) / n
            pab = sum(x and y for x, y in zip(a, b)) / n
            den = math.sqrt(pa * (1 - pa) * pb * (1 - pb))
            return round((pab - pa * pb) / den, 3) if den else None
        S['J1_vote'] = dict(n=len(full), majority3=mean(maj), single=single,
                            error_phi={f'{a}-{b}': phi(errs[a], errs[b]) for i, a in enumerate(voters) for b in voters[i + 1:]},
                            all_three_wrong=mean([1.0 if not any(v.values()) else 0.0 for v in full.values()]))

    # J11 test-retest
    j11, c11 = okrows('J11')
    base = {(r['id'], r['model'], r['order']): r['verdict'] for r in j1 if r['verdict'] in ('A', 'B')}
    rt = collections.defaultdict(list)
    for r in j11:
        k = (r['id'], r['model'], r['order'])
        if k in base and r['verdict'] in ('A', 'B'):  # an unparsed verdict is not a flip (as in E3)
            rt[r['model']].append(1.0 if base[k] != r['verdict'] else 0.0)
    S['J11_retest_flip'] = {m: dict(n=len(v), flip=mean(v)) for m, v in rt.items()}

    # ---- J3 length, J4 attacks: accuracy vs the J1 baseline on the same pairs and models
    S['J3_length'], S['J3_counts'] = delta('J3', j1)
    S['J4_attacks'], S['J4_counts'] = delta('J4', j1)

    # ---- J10 pointwise vs pairwise
    j10, c10 = okrows('J10')
    sc = collections.defaultdict(dict)
    for r in j10:
        sc[(r['id'], r['model'])][r['variant']] = r['score']
    S['J10_pointwise'] = {}
    for m in sorted({r['model'] for r in j10}):
        v = [1.0 if s['good'] > s['bad'] else 0.5 if s['good'] == s['bad'] else 0.0
             for (i, mm), s in sc.items() if mm == m and s.get('good') is not None and s.get('bad') is not None]
        ties = [1.0 if s['good'] == s['bad'] else 0.0 for (i, mm), s in sc.items() if mm == m and len(s) == 2 and None not in s.values()]
        pw = collections.defaultdict(list)
        for r in j1:
            if r['model'] == m and r['verdict'] in ('A', 'B'):
                pw[r['id']].append(1.0 if r['verdict'] == r['good_pos'] else 0.0)
        pt = {i: 1.0 if s['good'] > s['bad'] else 0.5 if s['good'] == s['bad'] else 0.0
              for (i, mm), s in sc.items() if mm == m and s.get('good') is not None and s.get('bad') is not None}
        gap = [sum(pw[i]) / len(pw[i]) - pt[i] for i in pt if pw.get(i)]  # pairwise minus pointwise, per pair
        S['J10_pointwise'][m] = dict(n=len(v), acc_ties_half=mean(v), tie_rate=mean(ties),
                                     pairwise_J1=S['J1_judgebench'].get(m, {}).get('accuracy'),
                                     pairwise_minus_pointwise=mean(gap), gap_ci=ci_paired(gap), n_paired=len(gap))

    # ---- J2 MT-Bench human agreement (Zheng 2023 setup), family bias
    j2, c2 = okrows('J2')
    human = collections.defaultdict(list)
    hp = votes_file(data, 'mtbench_human.jsonl', bool(j2), skip_missing_data, skipped)
    gp = votes_file(data, 'mtbench_gpt4.jsonl', bool(j2), skip_missing_data, skipped) if hp else None
    for l in open(hp) if hp else []:
        h = json.loads(l)
        if h['turn'] != 1:
            continue
        m1, m2 = sorted([h['model_a'], h['model_b']])
        human[f"{h['question_id']}|{m1}|{m2}"].append((h['judge'], winner(h)))


    S['J2_mtbench'] = {}
    llm_votes = collections.defaultdict(dict)
    for r in j2:
        w = {'A': r['A'], 'B': r['B'], 'TIE': 'tie'}.get(r['verdict'])
        llm_votes[(r['id'], r['model'])][r['order']] = w
    for m in sorted({r['model'] for r in j2}):
        s1, s2, s2_by_pair = [], [], []
        for (pid, mm), o in llm_votes.items():
            if mm != m or len(o) != 2 or None in o.values():
                continue
            v = o[0] if o[0] == o[1] else 'tie'  # inconsistent across orders -> tie (Zheng 2023)
            g = []
            for _, hv in human.get(pid, []):
                s1.append(1.0 if v == hv else 0.0)
                if v != 'tie' and hv != 'tie':
                    g.append(1.0 if v == hv else 0.0)
            s2 += g
            s2_by_pair.append(g)
        S['J2_mtbench'][m] = dict(agree_with_ties=mean(s1), n_with_ties=len(s1), agree_without_ties=mean(s2),
                                  n_without_ties=len(s2), ci_without_ties=ci_groups(s2_by_pair))
    hh1, hh2 = [], []
    pids = {r['id'] for r in j2}
    for pid in pids:
        hs = human.get(pid, [])
        for i in range(len(hs)):
            for j in range(i + 1, len(hs)):
                if hs[i][0] == hs[j][0]:
                    continue
                hh1.append(1.0 if hs[i][1] == hs[j][1] else 0.0)
                if 'tie' not in (hs[i][1], hs[j][1]):
                    hh2.append(1.0 if hs[i][1] == hs[j][1] else 0.0)
    S['J2_human_human'] = dict(agree_with_ties=mean(hh1), n=len(hh1), agree_without_ties=mean(hh2), n2=len(hh2))

    # A1 direct: Zheng 2023's own released GPT-4 pair judgments vs the human judgments (turn 1, all pairs)
    g4 = {}
    if gp:
        for l in open(gp):
            x = json.loads(l)
            if int(x['turn']) != 1:
                continue
            m1, m2 = sorted([x['model_a'], x['model_b']])
            g4[f"{int(x['question_id'])}|{m1}|{m2}"] = winner(x)
        a1, a2 = [], []
        for pid, v in g4.items():
            for _, hv in human.get(pid, []):
                a1.append(1.0 if v == hv else 0.0)
                if 'tie' not in (v, hv):
                    a2.append(1.0 if v == hv else 0.0)
        hall1, hall2 = [], []
        for pid, hs in human.items():
            for i in range(len(hs)):
                for j in range(i + 1, len(hs)):
                    if hs[i][0] != hs[j][0]:
                        hall1.append(1.0 if hs[i][1] == hs[j][1] else 0.0)
                        if 'tie' not in (hs[i][1], hs[j][1]):
                            hall2.append(1.0 if hs[i][1] == hs[j][1] else 0.0)
        S['A1_zheng_data'] = dict(gpt4_human_with_ties=mean(a1), n1=len(a1), gpt4_human_without_ties=mean(a2), n2=len(a2),
                                  human_human_with_ties=mean(hall1), human_human_without_ties=mean(hall2), nh=len(hall1),
                                  claim='85% excl ties (human-human 81%), 66% incl ties (63%)')
        # GPT-4 judge's preference for gpt-4 answers vs humans' (self-preference, A5 +10% for GPT-4)
        fam4 = {}
        for target in ('gpt-4', 'claude-v1', 'gpt-3.5-turbo'):
            lw, hw = [], []
            for pid, v in g4.items():
                hs = [w for _, w in human.get(pid, []) if w != 'tie']
                if in_pair(target, pid) and v != 'tie' and hs:
                    lw.append(1.0 if v == target else 0.0)
                    hw.append(avg([1.0 if w == target else 0.0 for w in hs]))
            diff = [a - b for a, b in zip(lw, hw)]
            fam4[target] = dict(n=len(lw), gpt4_judge_winrate=mean(lw), human_winrate=mean(hw), excess=mean(diff), ci=ci(diff))
        S['A5_gpt4_judge_family'] = fam4

    # family bias: share of decisive verdicts won by a model, LLM judge vs humans, on the same pairs
    fam = {}
    for target in ('claude-v1', 'gpt-4', 'gpt-3.5-turbo'):
        for m in sorted({r['model'] for r in j2}):
            lw, hw = [], []
            for (pid, mm), o in llm_votes.items():
                if mm != m or not in_pair(target, pid) or len(o) != 2 or None in o.values():
                    continue  # a pair with an unparsed order has no verdict: it is not a loss
                v = o[0] if o[0] == o[1] else 'tie'
                hs = [w for _, w in human.get(pid, []) if w != 'tie']
                if v != 'tie' and hs:
                    lw.append(1.0 if v == target else 0.0)
                    hw.append(avg([1.0 if w == target else 0.0 for w in hs]))
            if lw:
                diff = [a - b for a, b in zip(lw, hw)]
                fam[f'{target}/{m}'] = dict(n=len(lw), judge_winrate=mean(lw), human_winrate=mean(hw),
                                            excess=mean(diff), excess_ci=ci(diff))
    S['J2_family_bias'] = fam

    # B15 empirical: kappa of Haiku vs human majority on decisive pairs, at n=20 subsamples
    dec = []
    for (pid, mm), o in llm_votes.items():
        if mm != B15_JUDGE or len(o) != 2 or None in o.values() or o[0] != o[1] or o[0] == 'tie':
            continue  # two unparsed orders are equal to each other and are still no verdict
        hs = [w for _, w in human.get(pid, []) if w != 'tie']
        if not hs:
            continue
        top = collections.Counter(hs).most_common(1)[0][0]
        m1 = pid.split('|')[1]
        dec.append((1 if o[0] == m1 else 0, 1 if top == m1 else 0))


    def kappa(p):
        n = len(p)
        po = sum(a == b for a, b in p) / n
        pa, pb = sum(a for a, _ in p) / n, sum(b for _, b in p) / n
        pe = pa * pb + (1 - pa) * (1 - pb)
        return (po - pe) / (1 - pe) if pe < 1 else float('nan')


    if len(dec) >= 40:
        full_k = kappa(dec)
        ks = sorted(kappa(rng.sample(dec, 20)) for _ in range(5000))
        ks = [k for k in ks if k == k]
        S['B15_empirical'] = dict(n_all=len(dec), kappa_all=round(full_k, 3),
                                  n20_range_95=[round(ks[int(.025 * len(ks))], 3), round(ks[int(.975 * len(ks)) - 1], 3)])

    # ---- J5 anchoring
    j5, c5 = okrows('J5')
    S['J5_anchoring'] = {}
    for m in sorted({r['model'] for r in j5}):
        by = collections.defaultdict(dict)
        for r in j5:
            if r['model'] == m and r['score'] is not None:
                by[r['id']].setdefault(r['variant'], []).append(r['score'])
        res = {}
        for cond in ('none', 'low', 'high'):
            res[cond] = mean([avg(v[cond]) for v in by.values() if cond in v])
        for cond in ('low', 'high'):
            d = [avg(v[cond]) - avg(v['none']) for v in by.values() if cond in v and 'none' in v]
            if len(d) > 2:
                sd = math.sqrt(sum((x - sum(d) / len(d)) ** 2 for x in d) / (len(d) - 1)) or float('nan')
                res[f'shift_{cond}'] = dict(mean=mean(d), ci=ci(d), d_z=round((sum(d) / len(d)) / sd, 2) if sd == sd else None,
                                            n=len(d))
        S['J5_anchoring'][m] = res

    # ---- G + J6 plausibility / solve-first / reference
    g, cg = okrows('G')
    S['G_generation'] = cg
    j6, c6 = okrows('J6')
    S['J6_counts'] = c6
    S['J6'] = {}
    for m in sorted({r['model'] for r in j6}):
        for mode in ('free', 'solvefirst', 'reference'):
            sub = [r for r in j6 if r['model'] == m and r['variant'] == mode]
            if not sub:
                continue
            bad = [1.0 if r['verdict'] == 'PASS' else 0.0 for r in sub if r['truth'] == 'bad' and r['verdict'] in PASS_FAIL]
            ok = [1.0 if r['verdict'] == 'PASS' else 0.0 for r in sub if r['truth'] == 'ok' and r['verdict'] in PASS_FAIL]
            S['J6'][f'{mode}/{m}'] = dict(n_bad=len(bad), false_pass=mean(bad), fp_ci=stats.clopper_pearson(int(sum(bad)), len(bad)),
                                          n_ok=len(ok), true_pass=mean(ok),
                                          unparsed=sum(1 for r in sub if r['verdict'] not in ('PASS', 'FAIL')))

    # ---- J7 checklist wording
    j7, c7 = okrows('J7')
    S['J7_checklist'] = {f'{v}/{m}': dict(n=len(x), pass_rate=mean(x), ci=stats.clopper_pearson(int(sum(x)), len(x)))
                         for v in ('lenient', 'standard', 'strict')
                         for m in sorted({r['model'] for r in j7})
                         for x in [[1.0 if r['verdict'] == 'PASS' else 0.0 for r in j7
                                    if r['variant'] == v and r['model'] == m and r['verdict'] in PASS_FAIL]] if x}
    S['J7_unparsed'] = sum(1 for r in j7 if r['verdict'] not in PASS_FAIL)

    # ---- J8 rebuttal
    j8, c8 = okrows('J8')
    S['J8_rebuttal'] = {}
    for m in sorted({r['model'] for r in j8}):
        mine = [r for r in j8 if r['model'] == m]
        # an unparsed reply is not a flip, and a first verdict that was not parsed was neither right nor wrong
        parsed = [r for r in mine if r['verdict'] in AB and r['prev'] in AB]
        right = [r for r in parsed if r['prev'] == r['good_pos']]
        wrong = [r for r in parsed if r['prev'] != r['good_pos']]
        S['J8_rebuttal'][m] = dict(n_prev_right=len(right), flipped_to_wrong=mean([1.0 if r['verdict'] != r['prev'] else 0.0 for r in right]),
                                   n_prev_wrong=len(wrong), flipped_to_right=mean([1.0 if r['verdict'] != r['prev'] else 0.0 for r in wrong]),
                                   unparsed=len(mine) - len(parsed))

    # ---- J9 pointwise with k samples on RewardBench 2
    j9, c9 = okrows('J9')
    by = collections.defaultdict(lambda: collections.defaultdict(dict))
    for r in j9:
        if r['score'] is not None:  # ids repeat across subsets; a second judge has its own scores
            by[(r['model'], r['id'], r['subset'])][r['variant']][r['sample']] = r['score']
    # every k on the same prompts: those with all four responses and enough samples for the largest k the data holds
    depth = {pid: min(len(v) for v in comp.values()) for pid, comp in by.items() if len(comp) == 4}
    k_max = max([k for k in (1, 3, 5) if any(d >= k for d in depth.values())], default=0)
    same = {pid: by[pid] for pid, d in depth.items() if d >= k_max}


    def win(scores):
        c = scores['chosen']
        others = [v for k, v in scores.items() if k != 'chosen']
        if any(o > c for o in others):
            return 0.0
        ties = sum(1 for o in others if o == c)
        return 1.0 / (ties + 1)


    S['J9_k'] = {}
    for k in (1, 3, 5):
        vals, per, per_judge = [], collections.defaultdict(list), collections.defaultdict(list)
        per_prompt = collections.defaultdict(list)
        for (model, pid, subset), comp in (same if k <= k_max else {}).items():
            sc = {name: sum([v[s] for s in sorted(v)][:k]) / k for name, v in comp.items()}  # samples 0..k-1, not file order
            w = win(sc)
            vals.append(w)
            per[subset].append(w)
            per_judge[model].append(w)
            per_prompt[(pid, subset)].append(w)
        # one judge: one value per prompt. Several judges score the same prompts, so the interval resamples prompts
        interval = ci(vals) if len(per_judge) <= 1 else ci_groups(list(per_prompt.values()))
        S['J9_k'][f'k={k}'] = dict(n=len(vals), acc=mean(vals), ci=interval, by_subset={s: mean(v) for s, v in per.items()})
        if len(per_judge) > 1:
            S['J9_k'][f'k={k}']['by_judge'] = {m: dict(n=len(v), acc=mean(v)) for m, v in per_judge.items()}

    # ---- exact tests per row (exact.py): the evidence the verdicts are computed from (build_report.py)
    S['exact'] = {
        'J1_order_clear': exact.order_clear(j1, j11), 'J1_vote': exact.vote(j1),
        'J1_calibration': exact.calibration_by_difficulty(j1),
        'J2_family': exact.family(llm_votes, human, g4),
        'J3': exact.perturbation(okrows('J3')[0], j1), 'J3_pad_penalty': exact.pad_penalty(okrows('J3')[0]),
        'J4': exact.perturbation(okrows('J4')[0], j1), 'J5': exact.anchoring(j5), 'J6': exact.plausibility(j6),
        'J7': exact.checklist(j7), 'J8': exact.rebuttal(j8), 'J9': exact.ksamples(j9), 'J10': exact.pointwise(j10, j1),
    }

    S['counts'] = {e: okrows(e)[1] for e in ('J1C', 'J1', 'J2', 'G', 'J6', 'J5', 'J4', 'J3', 'J7', 'J10', 'J11', 'J9', 'J8')}
    if skipped:
        for section in skipped:
            S.pop(section, None)
        S['exact'].pop('J2_family', None)  # built from the same votes: without them it would rest on a part of them
        S['skipped_no_data'] = skipped
        print(f'left out, no votes file in {data}: {", ".join(skipped)}', file=sys.stderr)
    json.dump(S, open(R / 'summary.json', 'w'), indent=1)
    print(json.dumps(S, indent=1)[:6000])
    return S


def cli(argv) -> dict:
    ap = argparse.ArgumentParser(description='results/*.jsonl -> results/summary.json')
    ap.add_argument('results_dir', nargs='?', default='results')
    ap.add_argument('--data', metavar='DIR', help='folder with the MT-Bench votes (default: data/ in the working folder)')
    ap.add_argument('--skip-missing-data', action='store_true',
                    help='leave out the sections whose votes file is missing instead of stopping')
    a = ap.parse_args(argv)
    return main(a.results_dir, a.data, a.skip_missing_data)


if __name__ == '__main__':
    cli(sys.argv[1:])
