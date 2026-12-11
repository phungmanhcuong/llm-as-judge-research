import pytest

from textkit.wrap import indent, truncate, wrap


def test_wrap_fills_lines_greedily():
    assert wrap("the quick brown fox jumps", 11) == ["the quick", "brown fox", "jumps"]
    assert wrap("one two", 80) == ["one two"]


def test_wrap_gives_a_long_word_its_own_line():
    assert wrap("a extraordinarily b", 5) == ["a", "extraordinarily", "b"]


def test_wrap_ignores_extra_spaces_and_empty_text():
    assert wrap("  one   two  ", 80) == ["one two"]
    assert wrap("", 10) == [] and wrap("   ", 10) == []


def test_wrap_needs_a_positive_width():
    with pytest.raises(ValueError):
        wrap("text", 0)


def test_truncate_cuts_and_marks():
    assert truncate("hello world", 8) == "hello..."
    assert truncate("hello", 5) == "hello" and truncate("hello", 80) == "hello"
    assert truncate("hello world", 7, ellipsis="~") == "hello ~"
    assert len(truncate("x" * 100, 10)) == 10


def test_truncate_needs_room_for_the_ellipsis():
    with pytest.raises(ValueError):
        truncate("hello world", 2)


def test_indent_prefixes_lines():
    assert indent("a\nb", "  ") == "  a\n  b"
    assert indent("a", "> ") == "> a"
