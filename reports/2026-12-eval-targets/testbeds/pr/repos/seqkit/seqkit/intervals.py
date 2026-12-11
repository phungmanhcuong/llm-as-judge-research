"""Closed intervals as (low, high) pairs with low <= high."""

from __future__ import annotations


def merge(intervals) -> list[tuple]:
    """The same set of points as sorted intervals that do not overlap. Intervals that overlap or share an end point
    become one. The argument is not modified."""
    out: list[tuple] = []
    for low, high in sorted(intervals):
        if out and low <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], high))
        else:
            out.append((low, high))
    return out


def overlaps(a: tuple, b: tuple) -> bool:
    """True when the two closed intervals share at least one point."""
    return a[0] <= b[1] and b[0] <= a[1]


def total_length(intervals) -> float:
    """The length covered by the intervals, counting overlapping parts once."""
    return sum(high - low for low, high in merge(intervals))
