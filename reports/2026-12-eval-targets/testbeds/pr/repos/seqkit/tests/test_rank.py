import pytest

from seqkit.rank import dense_rank, median, top_k


def test_top_k_largest_first():
    assert top_k([3, 9, 1, 7], 2) == [9, 7]
    assert top_k(["pear", "fig", "banana"], 1, key=len) == ["banana"]
    assert top_k([1, 2], 5) == [2, 1] and top_k([1, 2], 0) == []


def test_top_k_keeps_the_input_order_of_equal_items():
    rows = [("a", 2), ("b", 5), ("c", 2), ("d", 5)]
    assert top_k(rows, 3, key=lambda r: r[1]) == [("b", 5), ("d", 5), ("a", 2)]


def test_top_k_rejects_a_negative_k():
    with pytest.raises(ValueError):
        top_k([1], -1)


def test_median_of_odd_and_even_counts():
    assert median([5, 1, 3]) == 3 and median([4, 1, 3, 2]) == 2.5
    assert median([7]) == 7


def test_dense_rank_shares_ranks():
    assert dense_rank([10, 30, 20]) == [3, 1, 2]
    assert dense_rank([5, 9, 9, 1]) == [2, 1, 1, 3]
    assert dense_rank([]) == []
