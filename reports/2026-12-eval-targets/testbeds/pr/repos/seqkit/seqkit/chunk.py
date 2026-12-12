"""Cut a sequence into pieces."""

from __future__ import annotations


def chunks(seq, n: int) -> list[list]:
    """Consecutive pieces of n items; the last one may be shorter."""
    if n < 1:
        raise ValueError("n must be at least 1")
    return [list(seq[i:i + n]) for i in range(0, len(seq), n)]


def windows(seq, n: int) -> list[list]:
    """Every run of n consecutive items, in order; none when the sequence is shorter than n."""
    if n < 1:
        raise ValueError("n must be at least 1")
    return [list(seq[i:i + n]) for i in range(len(seq) - n + 1)]
