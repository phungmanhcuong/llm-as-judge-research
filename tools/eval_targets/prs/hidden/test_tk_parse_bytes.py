import pytest

from textkit.numfmt import parse_bytes


@pytest.mark.parametrize("text", ["-1 KiB", "-0.5MiB", "inf GiB", "1e3 KiB", "nan B", "+5 B", "1_000 B"])
def test_parse_bytes_takes_plain_non_negative_numbers_only(text):
    with pytest.raises(ValueError):
        parse_bytes(text)
