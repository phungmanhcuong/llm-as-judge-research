from seqkit.search import find_first


def test_the_first_of_several_equal_items():
    assert find_first([1, 2, 2, 2, 3], 2) == 1 and find_first([5, 5], 5) == 0
    assert find_first([1, 1, 4, 4, 4], 4) == 2
