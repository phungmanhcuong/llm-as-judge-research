import pytest

from storekit.expr import evaluate


@pytest.mark.parametrize("text", ["2 ** 100000", "9 ** 9 ** 3", "10 ** 65", "1000001 ** 2", "(-8) ** 0.5"])
def test_a_power_stays_small_and_real(text):
    with pytest.raises(ValueError):
        evaluate(text)
