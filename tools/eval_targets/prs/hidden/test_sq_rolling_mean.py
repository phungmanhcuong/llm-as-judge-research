from seqkit.rank import rolling_mean


def test_no_window_fits():
    assert rolling_mean([1, 2, 3], 4) == [] and rolling_mean([], 2) == []
