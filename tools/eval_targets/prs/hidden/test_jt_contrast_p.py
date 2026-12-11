import pytest

from verdict import Contrast


def test_a_nan_p_is_refused():
    with pytest.raises(ValueError):
        Contrast("t1", 0.1, float("nan"))
