import pytest

from textkit.duration import parse_duration


@pytest.mark.parametrize("text", ["", "   "])
def test_text_without_any_part_is_rejected(text):
    with pytest.raises(ValueError):
        parse_duration(text)
