from seqkit.search import find_first, insert_sorted


def test_find_first_returns_the_index():
    xs = [2, 3, 5, 7, 11, 13]
    assert [find_first(xs, x) for x in xs] == [0, 1, 2, 3, 4, 5]
    assert find_first(["ant", "bee", "cat"], "bee") == 1


def test_find_first_returns_minus_one_when_absent():
    xs = [2, 3, 5, 7]
    assert find_first(xs, 4) == -1 and find_first(xs, 1) == -1 and find_first(xs, 99) == -1
    assert find_first([], 1) == -1


def test_insert_sorted_keeps_the_order():
    xs = [1, 3, 5]
    assert insert_sorted(xs, 4) == 2 and xs == [1, 3, 4, 5]
    assert insert_sorted(xs, 0) == 0 and insert_sorted(xs, 9) == 5
    assert insert_sorted(xs, 3) == 3 and xs == [0, 1, 3, 3, 4, 5, 9]  # after the equal item
