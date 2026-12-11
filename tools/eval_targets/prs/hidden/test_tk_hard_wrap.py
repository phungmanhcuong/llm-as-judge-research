import pytest

from textkit.wrap import hard_wrap


@pytest.mark.parametrize("width", [-1, -8])
def test_a_negative_width_is_refused(width):
    with pytest.raises(ValueError):
        hard_wrap("abcdef", width)
