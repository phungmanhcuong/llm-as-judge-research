from textkit.table import render


def test_columns_beyond_the_align_string_are_left_aligned():
    text = render([["a", 1, "x"], ["bb", 22, "yy"]], ["k", "n", "note"], align="lr")
    assert text.splitlines() == ["k  |  n | note", "---+----+-----", "a  |  1 | x", "bb | 22 | yy"]
