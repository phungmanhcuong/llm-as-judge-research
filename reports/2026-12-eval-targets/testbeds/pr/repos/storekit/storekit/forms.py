"""Checks for single form fields."""

from __future__ import annotations

import re

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")


def parse_int(text: str, low: int, high: int) -> int:
    """The whole number in the field, when it lies in low..high (both ends allowed); else a ValueError."""
    try:
        value = int(text.strip())
    except ValueError:
        raise ValueError(f"not a whole number: {text!r}") from None
    if not low <= value <= high:
        raise ValueError(f"{value} is outside {low}..{high}")
    return value


def valid_email(text: str) -> bool:
    """A loose syntax check: something@host.tld with no spaces, at most 254 characters."""
    return len(text) <= 254 and bool(_EMAIL.fullmatch(text))
