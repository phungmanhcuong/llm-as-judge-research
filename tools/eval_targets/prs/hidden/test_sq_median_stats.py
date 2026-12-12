from seqkit.rank import median


def test_no_values_have_no_median():
    assert median([]) is None and median(iter(())) is None
