from seqkit.rank import competition_rank


def test_ranks_after_a_tie_are_skipped():
    assert competition_rank([5, 9, 9, 1]) == [3, 1, 1, 4]
    assert competition_rank([2, 2, 2]) == [1, 1, 1] and competition_rank([1, 3, 3, 3, 0]) == [4, 1, 1, 1, 5]
