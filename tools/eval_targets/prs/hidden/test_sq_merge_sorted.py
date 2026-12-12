from seqkit.intervals import merge


def test_merge_leaves_its_argument_alone():
    given = [(8, 9), (1, 2), (5, 6)]
    assert merge(given) == [(1, 2), (5, 6), (8, 9)] and given == [(8, 9), (1, 2), (5, 6)]


def test_merge_takes_any_iterable():
    assert merge(((5, 7), (1, 6))) == [(1, 7)]
    assert merge(iter([(3, 4), (1, 2)])) == [(1, 2), (3, 4)]
