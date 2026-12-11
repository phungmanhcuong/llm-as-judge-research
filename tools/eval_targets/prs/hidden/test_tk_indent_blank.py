from textkit.wrap import indent


def test_blank_lines_are_not_prefixed():
    assert indent("a\n\nb\n", "  ") == "  a\n\n  b\n"
    assert indent("a\n   \nb", "> ") == "> a\n   \n> b"
