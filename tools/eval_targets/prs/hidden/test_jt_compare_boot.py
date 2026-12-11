import random

import compare


def reference(xs, n):
    """The interval as compare.boot computed it so far."""
    rng = random.Random(0)
    means = sorted(sum(rng.choices(xs, k=len(xs))) / len(xs) for _ in range(n))
    return [round(means[int(0.025 * n)], 4), round(means[int(0.975 * n) - 1], 4)]


def test_the_intervals_do_not_change():
    xs = [0.11, 0.52, 0.93, 0.34, 0.75, 0.16, 0.87, 0.48, 0.29, 0.61, 0.05, 0.99, 0.42, 0.68, 0.23]
    for n in (40, 200, 1000):
        assert compare.boot(xs, n=n) == reference(xs, n)
