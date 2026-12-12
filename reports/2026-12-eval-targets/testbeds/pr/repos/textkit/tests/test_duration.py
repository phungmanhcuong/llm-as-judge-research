import pytest

from textkit.duration import format_duration, parse_duration


def test_parse_duration_adds_the_units():
    assert parse_duration("1h30m") == 5400
    assert parse_duration("45s") == 45
    assert parse_duration("2d3h4m5s") == 2 * 86400 + 3 * 3600 + 4 * 60 + 5
    assert parse_duration("90m") == 5400


@pytest.mark.parametrize("text", ["abc", "5x", "1m1h", "1h1h", "h", "10", "1h,30m", "-1h"])
def test_parse_duration_rejects_other_text(text):
    with pytest.raises(ValueError):
        parse_duration(text)


def test_format_duration_leaves_out_zero_units():
    assert format_duration(5400) == "1h30m"
    assert format_duration(90) == "1m30s"
    assert format_duration(3725) == "1h2m5s"
    assert format_duration(86400 + 5) == "1d5s"
    assert format_duration(59) == "59s" and format_duration(0) == "0s"


def test_format_duration_rejects_negative_values():
    with pytest.raises(ValueError):
        format_duration(-1)


def test_format_and_parse_agree():
    for seconds in (59, 150, 3599, 7384, 93784, 172799):
        assert parse_duration(format_duration(seconds)) == seconds
