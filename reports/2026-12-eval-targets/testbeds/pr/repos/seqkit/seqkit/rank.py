"""Order statistics of small lists."""

from __future__ import annotations


def top_k(items, k: int, key=None) -> list:
    """The k largest items, largest first; equal items keep their input order."""
    if k < 0:
        raise ValueError("k must not be negative")
    return sorted(items, key=key, reverse=True)[:k]


def median(values) -> float | None:
    """The middle value (the mean of the two middle values for an even count); None for no values."""
    xs = sorted(values)
    if not xs:
        return None
    mid = len(xs) // 2
    if len(xs) % 2:
        return xs[mid]
    return (xs[mid - 1] + xs[mid]) / 2


def dense_rank(values: list) -> list[int]:
    """Rank 1 for the largest value; equal values share a rank and the next rank follows directly ("1223")."""
    order = sorted(set(values), reverse=True)
    return [order.index(v) + 1 for v in values]
