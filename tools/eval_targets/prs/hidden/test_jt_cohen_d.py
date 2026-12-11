import stats


def test_no_spread_gives_no_effect_size():
    assert stats.cohen_d([1, 1, 1], [2, 2, 2]) is None
    assert stats.cohen_d([3, 3], [3, 3]) is None
