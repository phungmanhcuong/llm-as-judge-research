from textkit.slug import title_case


def test_a_small_word_that_opens_the_title_is_capitalised():
    assert title_case("the lord of the rings", small_words=True) == "The Lord of the Rings"
    assert title_case("a tale of two cities", small_words=True) == "A Tale of Two Cities"
