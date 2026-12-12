import pytest

from textkit.table import render


def test_render_pads_columns_and_rules_the_header():
    text = render([["apple", 3], ["fig", 12]], ["name", "count"])
    assert text.splitlines() == ["name  | count", "------+------", "apple | 3", "fig   | 12"]


def test_render_has_no_trailing_spaces():
    text = render([["a", "long cell"], ["b", "x"]], ["k", "v"])
    assert all(line == line.rstrip() for line in text.splitlines())


def test_render_with_no_rows_shows_the_header():
    assert render([], ["a", "b"]).splitlines() == ["a | b", "--+--"]


def test_render_rejects_a_row_of_the_wrong_length():
    with pytest.raises(ValueError):
        render([["only one"]], ["a", "b"])
