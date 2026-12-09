"""T2: recompute the report's statistical claims (stdlib only).
B15  kappa 0.80 at n=20 balanced -> 95% interval about [0.49, 1.00]; +/-0.10 on sensitivity needs 50-100 per class.
B16  bias-corrected pass rate (Rogan-Gladen) recovers the true rate; the raw judge pass rate does not.
B4   with correlated errors, a well-chosen single judge can beat a 5-judge majority vote.
python3 tools/math_check.py -> results/math_check.json"""
import json
import math
import random

out = {}
rng = random.Random(7)


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    pa = sum(a for a, _ in pairs) / n
    pb = sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


# B15: 20 balanced items, 18 agreements (1 disagreement in each class) -> kappa 0.80
items = [(1, 1)] * 9 + [(1, 0)] + [(0, 0)] * 9 + [(0, 1)]
k0 = kappa(items)
boots = sorted(kappa([rng.choice(items) for _ in items]) for _ in range(20000))
lo, hi = boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]
# analytic large-sample SE (Cohen 1960 simple form): sqrt(po(1-po)/(n(1-pe)^2))
po, pe, n = 0.9, 0.5, 20
se = math.sqrt(po * (1 - po) / (n * (1 - pe) ** 2))
out['B15_kappa'] = dict(kappa=round(k0, 3), bootstrap_95=[round(lo, 3), round(min(hi, 1.0), 3)],
                        wald_95=[round(k0 - 1.96 * se, 3), round(min(1.0, k0 + 1.96 * se), 3)])


def wilson_half(p, n, z=1.96):
    d = 1 + z * z / n
    return z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d


need = {}
for p in (0.95, 0.9, 0.8, 0.7, 0.5):
    need[str(p)] = next(n for n in range(5, 1000) if wilson_half(p, n) <= 0.10)
out['B15_items_per_class_for_pm0.10'] = need

# B16: judge with sensitivity 0.85, specificity 0.70 on a population with true pass rate 0.40
sens, spec, true_p, N = 0.85, 0.70, 0.40, 2000
truth = [rng.random() < true_p for _ in range(N)]
judged = [(rng.random() < sens) if t else (rng.random() > spec) for t in truth]
raw = sum(judged) / N
corrected = (raw + spec - 1) / (sens + spec - 1)
out['B16_bias_correction'] = dict(true=true_p, raw_judge_rate=round(raw, 3), rogan_gladen=round(corrected, 3))

# B4: 5 judges, accuracies .90 .80 .78 .76 .75 on binary items; errors share a common "hard item" factor
def sim(rho, n=20000):
    accs = [0.90, 0.80, 0.78, 0.76, 0.75]
    best = maj = 0
    for _ in range(n):
        hard = rng.random() < rho  # with prob rho the item is 'hard': all judges err together with boosted rates
        votes = []
        for a in accs:
            err = 1 - a
            p_err = min(1, err / rho * 0.5) if hard and rho > 0 else err * (1 - 0.5) / (1 - rho) if rho > 0 else err
            votes.append(rng.random() > p_err)
        best += votes[0]
        maj += sum(votes) >= 3
    return round(best / n, 4), round(maj / n, 4)


out['B4_vote'] = {f'rho={r}': dict(zip(('best_single', 'majority5'), sim(r))) for r in (0.0, 0.15, 0.25, 0.35)}
# each judge's own accuracy is unchanged by rho (half its errors fall on the shared hard items); rho >= 0.125 keeps p<=1
json.dump(out, open('results/math_check.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
