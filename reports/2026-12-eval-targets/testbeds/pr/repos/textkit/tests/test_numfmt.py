import pytest

from textkit.numfmt import format_bytes, group_digits


def test_group_digits():
    assert group_digits(1234567) == "1,234,567"
    assert group_digits(1234) == "1,234"
    assert group_digits(12) == "12" and group_digits(0) == "0"
    assert group_digits(-1234) == "-1,234"
    assert group_digits(1234567, sep=" ") == "1 234 567"


def test_format_bytes_picks_the_unit():
    assert format_bytes(0) == "0 B" and format_bytes(512) == "512 B"
    assert format_bytes(1536) == "1.5 KiB"
    assert format_bytes(5 * 1024 ** 2) == "5.0 MiB"
    assert format_bytes(3 * 1024 ** 3) == "3.0 GiB"
    assert format_bytes(5000 * 1024 ** 3) == "5000.0 GiB"  # no unit above GiB


def test_format_bytes_rejects_a_negative_size():
    with pytest.raises(ValueError):
        format_bytes(-1)
