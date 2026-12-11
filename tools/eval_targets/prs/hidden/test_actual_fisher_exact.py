import math

import pytest

import stats


def test_fisher_p_is_an_exact_fraction():
    assert stats.fisher_exact([[3, 0], [0, 3]]) == 0.1 and stats.fisher_exact([[2, 2], [2, 2]]) == 1.0
    assert stats.fisher_exact([[8, 2], [1, 5]]) == pytest.approx(0.03497, abs=5e-6)  # 280 of 8008 tables
