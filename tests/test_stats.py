"""The exact tests and corrections behind every verdict word: each one against a brute-force or textbook value."""

import itertools
import math

import pytest

import stats


def brute_signflip(diffs):
    nz = [d for d in diffs if d]
    obs = abs(sum(nz))
    hits = sum(abs(sum(s * d for s, d in zip(signs, nz))) >= obs - 1e-12
               for signs in itertools.product((1, -1), repeat=len(nz)))
    return hits / 2 ** len(nz)


@pytest.mark.parametrize("diffs", [
    [1, 0.5, -0.5, 1, 1, 0.25, 0, 1],
    [0.5, 0.5, 0.5, -1, 0, 0, 0.25, 0.75, -0.25, 1, 1],
    [1 / 3, 2 / 3, -1 / 3, 1, 1 / 6, 0.5],
    [-1, -1, -1, -0.5],
])
def test_signflip_equals_full_enumeration(diffs):
    assert stats.signflip_p(diffs) == pytest.approx(brute_signflip(diffs), abs=1e-12)


def test_signflip_edge_cases():
    assert stats.signflip_p([]) == 1.0 and stats.signflip_p([0, 0, 0]) == 1.0
    assert stats.signflip_p([1] * 6) == pytest.approx(2 / 64)  # all six moved the same way: 2 of 64 sign patterns
    # a large sample stays exact: with equal steps the test is the exact binomial test of 300 of 560
    assert stats.signflip_p([0.5] * 300 + [-0.5] * 260) == pytest.approx(stats.binom_two_sided(300, 560), abs=1e-12)
    tails = sum(math.comb(560, i) for i in range(561) if i <= 260 or i >= 300)  # by hand: both tails, whole numbers
    assert stats.binom_two_sided(300, 560) == tails / 2 ** 560


def test_exact_tests_are_exact_fractions_the_same_on_every_python():
    """The p of 2 against 6 discordant pairs is 37/128 = 0.2890625 exactly. A sum of floating-point terms gave
    0.2890624999999995 on Python 3.9 and 0.2890625000000002 on 3.12, so its 6-decimal rounding differed."""
    assert stats.binom_two_sided(2, 8) == 37 / 128 and stats.mcnemar_exact(2, 6) == 37 / 128
    assert stats.binom_two_sided(3, 10) == 0.34375 and stats.binom_two_sided(3, 9) == 0.5078125
    assert round(stats.mcnemar_exact(2, 6), 6) == 0.289062 and round(stats.binom_two_sided(3, 11), 6) == 0.226562
    assert stats.binom_two_sided(1, 4, 0.25) == 1.0 and stats.binom_two_sided(4, 4, 0.25) == 1 / 256
    assert stats.binom_two_sided(0, 3, 0.0) == 1.0 and stats.binom_two_sided(1, 3, 0.0) == 0.0
    assert stats.fisher_exact([[3, 0], [0, 3]]) == 0.1 and stats.fisher_exact([[2, 2], [2, 2]]) == 1.0
    assert stats.fisher_exact([[8, 2], [1, 5]]) == pytest.approx(0.03497, abs=5e-6)  # 280 of 8008 tables


def test_binomial_and_mcnemar():
    assert stats.binom_two_sided(0, 6) == pytest.approx(2 / 64)
    assert stats.binom_two_sided(3, 10) == pytest.approx(0.34375)
    assert stats.mcnemar_exact(6, 0) == pytest.approx(0.03125)  # the reference arm of J6: 6 discordant, all one way
    assert stats.mcnemar_exact(5, 2) == pytest.approx(0.453125)
    assert stats.mcnemar_exact(0, 0) == 1.0


def test_clopper_pearson_gives_zero_of_n_an_upper_bound():
    lo, hi = stats.clopper_pearson(0, 99)
    assert lo == 0.0 and hi == pytest.approx(1 - 0.025 ** (1 / 99), abs=1e-4)  # 3.66%, not [0, 0]
    assert stats.clopper_pearson(99, 99)[1] == 1.0
    lo, hi = stats.clopper_pearson(6, 99)
    assert (lo, hi) == (pytest.approx(0.0226, abs=2e-4), pytest.approx(0.1273, abs=2e-4))
    assert stats.clopper_pearson(0, 0) is None


def test_holm_and_bh_against_hand_values():
    assert stats.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert stats.bh([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.04, 0.04])
    assert stats.holm([0.5]) == [0.5] and stats.bh([]) == []
    assert stats.holm([0.4, 0.4, 0.4]) == pytest.approx([1.0, 1.0, 1.0])  # capped at 1


def test_cohen_d_uses_the_two_variances_not_the_paired_sd():
    x, y = [1, 2, 3, 4], [2, 3, 4, 5]
    assert stats.cohen_d(x, y) == pytest.approx(-1 / math.sqrt(5 / 3), abs=1e-3)
    assert stats.cohen_d([1], [2]) is None


def test_contrast_summarises_a_paired_difference():
    c = stats.contrast([1, 1, 0, -1, 1])
    assert c["n"] == 5 and c["mean"] == 0.4 and c["up"] == 3 and c["down"] == 1
    assert c["p"] == pytest.approx(brute_signflip([1, 1, 0, -1, 1]))
    assert stats.contrast([])["p"] is None


def test_fisher_exact_against_textbook_tables():
    assert stats.fisher_exact([[3, 1], [1, 3]]) == pytest.approx(0.4857, abs=1e-4)  # the tea-tasting table
    assert stats.fisher_exact([[8, 2], [1, 5]]) == pytest.approx(0.0350, abs=1e-4)
    assert stats.fisher_exact([[0, 5], [5, 0]]) == pytest.approx(2 / 252, abs=1e-6)


def test_binomial_rejects_fractional_counts():
    assert stats.binom_two_sided(2.0, 6.0) == stats.binom_two_sided(2, 6)  # whole floats are fine
    with pytest.raises(TypeError):
        stats.mcnemar_exact(1.5, 2)
