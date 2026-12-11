from textkit.numfmt import group_digits


def test_digit_counts_that_are_a_multiple_of_three():
    assert group_digits(123) == "123" and group_digits(123456) == "123,456"
    assert group_digits(-100000) == "-100,000" and group_digits(999999999, sep=".") == "999.999.999"
