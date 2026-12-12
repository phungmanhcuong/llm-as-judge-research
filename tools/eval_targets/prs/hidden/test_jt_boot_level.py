import math
import random

import stats


def reference(xs, reps, seed=7):
    """The 95% interval as boot_mean computed it before the level argument."""
    r = random.Random(seed)
    n = len(xs)
    est = sorted(math.fsum(xs[r.randrange(n)] for _ in range(n)) / n for _ in range(reps))
    return [round(est[int(0.025 * reps)], 4), round(est[int(0.975 * reps) - 1], 4)]


def test_the_default_interval_is_unchanged():
    xs = [0.11, 0.52, 0.93, 0.34, 0.75, 0.16, 0.87, 0.48, 0.29, 0.61, 0.05, 0.99]
    for reps in (40, 200, 1000):
        assert stats.boot_mean(xs, reps=reps) == reference(xs, reps)
