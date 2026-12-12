"""Remove repeats and nesting."""

from __future__ import annotations


def unique(seq, key=None) -> list:
    """The first occurrence of every item, in input order. With key, items with an equal key count as repeats.
    Items (or keys) only need ==, they do not have to be hashable."""
    seen: list = []
    out = []
    for item in seq:
        k = key(item) if key else item
        if k not in seen:
            seen.append(k)
            out.append(item)
    return out


def flatten(nested, depth: int = 1) -> list:
    """Lists and tuples inside `nested` are replaced by their items, `depth` levels deep. Everything else,
    strings included, is an item."""
    out = []
    for item in nested:
        if isinstance(item, (list, tuple)) and depth > 0:
            out.extend(flatten(item, depth - 1))
        else:
            out.append(item)
    return out
