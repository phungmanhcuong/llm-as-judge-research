"""Durations as text: '1h30m' <-> 5400 seconds."""

from __future__ import annotations

import re

UNITS = {"d": 86400, "h": 3600, "m": 60, "s": 1}
_PART = re.compile(r"(\d+)([dhms])")


def parse_duration(text: str) -> int:
    """'1h30m' -> 5400. Units d, h, m, s; each at most once and the larger unit first. Anything else is a
    ValueError."""
    pos, total, seen = 0, 0, []
    while pos < len(text):
        m = _PART.match(text, pos)
        if not m:
            raise ValueError(f"bad duration: {text!r}")
        total += int(m.group(1)) * UNITS[m.group(2)]
        seen.append(m.group(2))
        pos = m.end()
    if not seen or seen != sorted(set(seen), key="dhms".index):
        raise ValueError(f"bad duration: {text!r}")
    return total


def format_duration(seconds: int) -> str:
    """5400 -> '1h30m', 0 -> '0s'. A unit whose count is zero is left out."""
    if seconds < 0:
        raise ValueError("seconds must not be negative")
    out = ""
    for unit in "dhm":
        if seconds >= UNITS[unit]:
            out += f"{seconds // UNITS[unit]}{unit}"
            seconds %= UNITS[unit]
    if seconds or not out:
        out += f"{seconds}s"
    return out
