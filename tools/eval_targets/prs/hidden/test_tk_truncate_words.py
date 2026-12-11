from textkit.wrap import truncate


def test_a_word_that_ends_exactly_at_the_cut_is_kept():
    assert truncate("the quick brown fox", 12, whole_words=True) == "the quick..."
    assert truncate("hello world foo", 14, whole_words=True) == "hello world..."
    assert truncate("hello world foo", 13, whole_words=True) == "hello..."
