import pytest

from storekit.expr import MAX_LEN, evaluate


def test_arithmetic_and_precedence():
    assert evaluate("1 + 2 * 3") == 7 and evaluate("(1 + 2) * 3") == 9
    assert evaluate("10 / 4") == 2.5 and evaluate("-3 + 5") == 2 and evaluate(" 2.5 * 2 ") == 5.0
    assert evaluate("-(2 + 3)") == -5 and evaluate("+4") == 4


@pytest.mark.parametrize("text", ["__import__('os').system('true')", "x + 1", "abs(-1)", "'a' * 3", "1 if 1 else 2",
                                  "(1).real", "[1, 2]", "1 +", "", "True + 1", "2 < 3", "1; 2"])
def test_everything_else_is_refused(text):
    with pytest.raises(ValueError):
        evaluate(text)


def test_division_by_zero_and_long_formulas():
    with pytest.raises(ValueError, match="division by zero"):
        evaluate("1 / (2 - 2)")
    with pytest.raises(ValueError):
        evaluate("1+" * MAX_LEN + "1")
