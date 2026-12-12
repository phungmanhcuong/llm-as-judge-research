from seqkit.intervals import merge, overlaps, total_length


def test_merge_joins_overlapping_and_touching_intervals():
    assert merge([(1, 3), (2, 5), (8, 9)]) == [(1, 5), (8, 9)]
    assert merge([(1, 2), (2, 3)]) == [(1, 3)]
    assert merge([(1, 10), (2, 3), (4, 5)]) == [(1, 10)]
    assert merge([]) == [] and merge([(4, 4)]) == [(4, 4)]


def test_merge_sorts_its_result():
    assert merge([(8, 9), (1, 2), (5, 6)]) == [(1, 2), (5, 6), (8, 9)]
    assert merge([(5, 7), (1, 6)]) == [(1, 7)]


def test_overlaps_counts_shared_end_points():
    assert overlaps((1, 3), (3, 5)) and overlaps((1, 9), (4, 5))
    assert not overlaps((1, 2), (3, 4)) and not overlaps((3, 4), (1, 2))


def test_total_length_counts_overlap_once():
    assert total_length([(0, 4), (2, 6), (10, 11)]) == 7
    assert total_length([]) == 0
