import pytest

from storekit.retry import retry


def flaky(failures, error=OSError):
    """A function that fails `failures` times, then returns the number of calls made."""
    calls = []

    def func():
        calls.append(1)
        if len(calls) <= failures:
            raise error("not yet")
        return len(calls)

    return func


def test_the_last_attempt_is_made():
    assert retry(flaky(2), attempts=3) == 3
    assert retry(flaky(0), attempts=1) == 1
