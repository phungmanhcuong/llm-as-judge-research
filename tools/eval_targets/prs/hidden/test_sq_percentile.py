from seqkit.rank import percentile


def test_the_top_percentile_and_a_single_value():
    assert percentile([1, 2, 3, 4, 5], 100) == 5 and percentile([10, 20], 100) == 20
    assert percentile([7], 50) == 7 and percentile([7], 0) == 7
