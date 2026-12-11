from seqkit.dedupe import flatten, unique


def test_unique_keeps_first_occurrences_in_order():
    assert unique([3, 1, 3, 2, 1]) == [3, 1, 2]
    assert unique("mississippi") == ["m", "i", "s", "p"]
    assert unique([]) == []


def test_unique_by_key():
    assert unique(["Ann", "ann", "Bob", "ANN"], key=str.lower) == ["Ann", "Bob"]
    assert unique([(1, "a"), (1, "b"), (2, "c")], key=lambda t: t[0]) == [(1, "a"), (2, "c")]


def test_flatten_one_level_by_default():
    assert flatten([1, [2, 3], (4, [5])]) == [1, 2, 3, 4, [5]]
    assert flatten([]) == [] and flatten([[], [1]]) == [1]


def test_flatten_depth():
    assert flatten([1, [2, [3, [4]]]], depth=2) == [1, 2, 3, [4]]
    assert flatten([1, [2]], depth=0) == [1, [2]]
