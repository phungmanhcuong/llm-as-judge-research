import pytest

from seqkit.intervals import expand_ranges


@pytest.mark.parametrize("text, limit", [("1-500", 100), ("5-20000", 10_000), ("1-6,10-15", 11)])
def test_the_limit_counts_numbers_not_parts(text, limit):
    with pytest.raises(ValueError):
        expand_ranges(text, limit=limit)
