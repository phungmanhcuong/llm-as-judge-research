"""Pages of a list, numbered from 1."""

from __future__ import annotations


def page_count(total: int, size: int) -> int:
    """How many pages of `size` items hold `total` items."""
    if size < 1:
        raise ValueError("size must be at least 1")
    return (total + size - 1) // size


def page(items: list, number: int, size: int) -> dict:
    """Page `number` of the items: dict(items, number, pages, total). Page 1 of an empty list is an empty page;
    any other number outside 1..pages is a ValueError."""
    pages = page_count(len(items), size)
    if number < 1 or number > max(pages, 1):
        raise ValueError(f"page {number} of {pages}")
    start = (number - 1) * size
    return dict(items=items[start:start + size], number=number, pages=pages, total=len(items))
