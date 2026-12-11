from textkit.csvlite import join_line, split_line


def test_a_quoted_field_keeps_its_spaces():
    assert split_line('a," b "', strip=True) == ["a", " b "]
    assert split_line(join_line(["k", " padded "]), strip=True) == ["k", " padded "]
