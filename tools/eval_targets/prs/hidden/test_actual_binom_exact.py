import math

import pytest

import stats


def test_binomial_p_is_an_exact_fraction_the_same_on_every_python():
    assert stats.binom_two_sided(2, 8) == 37 / 128 and stats.mcnemar_exact(2, 6) == 37 / 128
    assert stats.binom_two_sided(3, 10) == 0.34375 and stats.binom_two_sided(3, 9) == 0.5078125
    assert round(stats.mcnemar_exact(2, 6), 6) == 0.289062 and round(stats.binom_two_sided(3, 11), 6) == 0.226562
    assert stats.binom_two_sided(1, 4, 0.25) == 1.0 and stats.binom_two_sided(4, 4, 0.25) == 1 / 256
