from textkit.duration import format_duration


def test_whole_units_and_single_seconds():
    assert format_duration(60) == "1m" and format_duration(3600) == "1h" and format_duration(86400) == "1d"
    assert format_duration(61) == "1m1s" and format_duration(1) == "1s"
