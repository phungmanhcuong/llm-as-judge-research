from seqkit.intervals import gaps


def test_no_interval_in_the_range_is_one_gap():
    assert gaps([], 0, 10) == [(0, 10)]
    assert gaps([(20, 30)], 0, 10) == [(0, 10)]
