from textkit.wrap import wrap


def test_a_word_that_fits_exactly_stays_on_the_line():
    assert wrap("aaa bbb cc", 7) == ["aaa bbb", "cc"]
    assert wrap("ab cd", 5) == ["ab cd"]
    assert wrap("the quick brown fox", 9) == ["the quick", "brown fox"]
