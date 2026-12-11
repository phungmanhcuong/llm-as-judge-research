from textkit.table import render


def test_a_missing_value_is_an_empty_cell():
    assert render([["a", None], ["b", 0]], ["k", "v"]).splitlines() == ["k | v", "--+--", "a |", "b | 0"]
