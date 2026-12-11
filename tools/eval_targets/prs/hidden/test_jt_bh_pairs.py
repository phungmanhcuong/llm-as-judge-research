import pytest

import stats


def test_bh_values_come_back_in_the_input_order():
    assert stats.bh([0.04, 0.01]) == pytest.approx([0.04, 0.02])
    assert stats.bh([0.5, 0.01, 0.2]) == pytest.approx([0.5, 0.03, 0.3])
