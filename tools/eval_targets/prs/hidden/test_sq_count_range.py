from seqkit.search import count_in_range


def test_items_equal_to_the_upper_end_count():
    xs = [1, 3, 5, 7, 9]
    assert count_in_range(xs, 3, 7) == 3 and count_in_range(xs, 9, 9) == 1
    assert count_in_range([1, 2, 2, 2, 3], 2, 2) == 3
