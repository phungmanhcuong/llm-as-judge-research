"""Binary search in sorted lists."""

from __future__ import annotations


def find_first(xs: list, x) -> int:
    """Index of the first item equal to x in the sorted list xs; -1 when x is not there."""
    lo, hi = 0, len(xs)
    while lo < hi:
        mid = (lo + hi) // 2
        if xs[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    if lo < len(xs) and xs[lo] == x:
        return lo
    return -1


def insert_sorted(xs: list, x) -> int:
    """Insert x into the sorted list xs, after any equal items; returns the index it went to."""
    lo, hi = 0, len(xs)
    while lo < hi:
        mid = (lo + hi) // 2
        if x < xs[mid]:
            hi = mid
        else:
            lo = mid + 1
    xs.insert(lo, x)
    return lo
