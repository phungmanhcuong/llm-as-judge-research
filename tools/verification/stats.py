"""Exact tests and multiplicity corrections for the judge experiments (stdlib only).

Every test that decides a verdict word is exact: a sign-flip (paired permutation) test over items, computed by
convolution instead of sampling; McNemar's test as an exact binomial test on the discordant pairs; an exact binomial
test against a fixed rate; Clopper-Pearson intervals for proportions, so 0 of n gets an honest upper bound. Holm
corrects within one row of the re-check, Benjamini-Hochberg within one test of the domain table.
"""

from __future__ import annotations

import math
import random
from fractions import Fraction

MAX_GRID = 2_000_000  # cells of the exact sign-flip grid; a finer grid is refused, not approximated


def _scale(diffs: list[float]) -> list[int]:
    """The non-zero differences as signed integers on a common grid (the per-item values are small fractions)."""
    fr = [Fraction(d).limit_denominator(720) for d in diffs]
    den = 1
    for f in fr:
        den = den * f.denominator // math.gcd(den, f.denominator)
    return [int(f * den) for f in fr if f != 0]


def signflip_p(diffs: list[float]) -> float:
    """Exact two-sided p of the sign-flip test of mean(diffs) = 0: under the null each item's difference is as likely
    to have the other sign, so the p is the share of the 2^n sign patterns whose |sum| reaches the observed |sum|."""
    signed = _scale(diffs)
    if not signed:
        return 1.0
    ints = [abs(i) for i in signed]
    total = sum(ints)
    if 2 * total + 1 > MAX_GRID:
        raise ValueError("sign-flip grid too large for an exact test")
    obs = abs(sum(signed))
    dist = [0.0] * (2 * total + 1)
    dist[total] = 1.0  # offset: index total is a sum of 0
    lo = hi = total
    for a in ints:
        new = [0.0] * (2 * total + 1)
        for s in range(lo, hi + 1):
            p = dist[s]
            if p:
                new[s + a] += p / 2
                new[s - a] += p / 2
        dist, lo, hi = new, lo - a, hi + a
    p = math.fsum(dist[s] for s in range(2 * total + 1) if abs(s - total) >= obs)  # fsum: the same on every Python
    return min(1.0, p)


def _log_pmf(k: int, n: int, p: float) -> float:
    if p <= 0:
        return 0.0 if k == 0 else -math.inf
    if p >= 1:
        return 0.0 if k == n else -math.inf
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * math.log(p) + (n - k) * math.log(1 - p)


def binom_two_sided(k: int, n: int, p: float = 0.5) -> float:
    """Exact two-sided binomial p: the probability of every count no more likely than the observed one."""
    if k != int(k) or n != int(n):
        raise TypeError(f"counts must be whole numbers, got {k} of {n}")
    k, n = int(k), int(n)
    if n == 0:
        return 1.0
    # Whole-number arithmetic: with p = a/b the probability of i is C(n, i) a^i (b - a)^(n - i) / b^n. A sum of
    # floating-point terms gave 0.2890624999999995 on one Python and 0.2890625000000002 on another (the built-in sum
    # changed in 3.12), and a p rounded to 6 decimals then differed between them. The value here is exact.
    share = Fraction(p).limit_denominator(10 ** 9)
    a, b = share.numerator, share.denominator
    weight = [math.comb(n, i) * a ** i * (b - a) ** (n - i) for i in range(n + 1)]
    return min(1.0, float(Fraction(sum(w for w in weight if w <= weight[k]), b ** n)))


def mcnemar_exact(b: int, c: int) -> float:
    """Exact McNemar test: b and c are the two kinds of discordant pairs; under the null each is a fair coin."""
    return binom_two_sided(min(b, c), b + c, 0.5)


def fisher_exact(table: list[list[int]]) -> float:
    """Two-sided Fisher exact p of a 2x2 table [[a, b], [c, d]]: every table with the same margins that is no more
    likely than the observed one."""
    (a, b), (c, d) = table
    r1, c1, n = a + b, a + c, a + b + c + d

    def ways(x):  # tables with x in the first cell, in whole numbers: the p is exact and the same on every Python
        return math.comb(r1, x) * math.comb(n - r1, c1 - x)

    xs = range(max(0, c1 + r1 - n), min(r1, c1) + 1)
    return min(1.0, float(Fraction(sum(ways(x) for x in xs if ways(x) <= ways(a)), math.comb(n, c1))))


def _cdf(k: int, n: int, p: float) -> float:
    return math.fsum(math.exp(_log_pmf(i, n, p)) for i in range(k + 1))


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> list[float] | None:
    """Exact 95% interval of a proportion k/n; for 0/n the upper end is 1 - (alpha/2)^(1/n), not 0."""
    if n == 0:
        return None

    def solve(f, target):
        lo, hi = 0.0, 1.0
        for _ in range(80):
            mid = (lo + hi) / 2
            if f(mid) > target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    low = 0.0 if k == 0 else 1 - solve(lambda q: 1 - _cdf(k - 1, n, 1 - q), alpha / 2)
    high = 1.0 if k == n else solve(lambda q: _cdf(k, n, q), alpha / 2)
    return [round(low, 4), round(high, 4)]


def holm(ps: list[float]) -> list[float]:
    """Holm-adjusted p values, in the input order."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, ps[i] * (len(ps) - rank)))
        out[i] = run
    return out


def bh(ps: list[float]) -> list[float]:
    """Benjamini-Hochberg adjusted p values (false discovery rate), in the input order."""
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    out, prev = [0.0] * m, 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        prev = min(prev, ps[i] * m / rank)
        out[i] = prev
    return out


def boot_mean(xs: list[float], reps: int = 4000, seed: int = 7) -> list[float] | None:
    """95% percentile bootstrap interval of a mean over items (for reporting; decisions use the exact tests)."""
    if not xs:
        return None
    r = random.Random(seed)
    n = len(xs)
    est = sorted(math.fsum(xs[r.randrange(n)] for _ in range(n)) / n for _ in range(reps))
    return [round(est[int(0.025 * reps)], 4), round(est[int(0.975 * reps) - 1], 4)]


def cohen_d(x: list[float], y: list[float]) -> float | None:
    """Cohen's d as in arXiv:2608.25869 Eq. 2: difference of the means over the root mean of the two variances."""
    if len(x) < 2 or len(y) < 2:
        return None

    def var(v):
        m = sum(v) / len(v)
        return sum((a - m) ** 2 for a in v) / (len(v) - 1)

    den = math.sqrt((var(x) + var(y)) / 2)
    return round((sum(x) / len(x) - sum(y) / len(y)) / den, 3) if den else None


def contrast(diffs: list[float], seed: int = 7) -> dict:
    """A paired contrast over items: mean, bootstrap interval, exact sign-flip p, and the count of items that moved."""
    if not diffs:
        return dict(n=0, mean=None, ci=None, p=None, up=0, down=0)
    return dict(n=len(diffs), mean=round(math.fsum(diffs) / len(diffs), 4), ci=boot_mean(diffs, seed=seed),
                p=round(signflip_p(diffs), 6), up=sum(1 for d in diffs if d > 0), down=sum(1 for d in diffs if d < 0))
