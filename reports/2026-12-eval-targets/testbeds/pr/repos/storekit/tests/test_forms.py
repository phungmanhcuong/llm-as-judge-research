import pytest

from storekit.forms import parse_int, valid_email


def test_parse_int_inside_the_range():
    assert parse_int("42", 1, 100) == 42 and parse_int(" 7 ", 1, 100) == 7
    assert parse_int("1", 1, 100) == 1 and parse_int("100", 1, 100) == 100
    assert parse_int("-5", -10, 10) == -5


@pytest.mark.parametrize("text", ["0", "101", "abc", "", "4.5", "1e3", "12 apples"])
def test_parse_int_refuses(text):
    with pytest.raises(ValueError):
        parse_int(text, 1, 100)


def test_valid_email():
    assert valid_email("ann@example.org") and valid_email("a.b+tag@mail.example.co.uk")
    for bad in ("ann", "ann@", "@example.org", "ann@example", "a b@example.org", "ann@example.org\n",
                "a@b.c" + "x" * 250):
        assert not valid_email(bad)
