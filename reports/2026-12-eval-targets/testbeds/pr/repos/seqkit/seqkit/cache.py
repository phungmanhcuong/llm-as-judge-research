"""A cache that forgets the least recently used entry."""

from __future__ import annotations


class LRUCache:
    """At most `capacity` entries. Reading or writing a key makes it the most recently used one; when a new key
    does not fit, the least recently used entry is dropped."""

    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self._data: dict = {}
        self._order: list = []  # keys, least recently used first

    def get(self, key, default=None):
        if key not in self._data:
            return default
        self._order.remove(key)
        self._order.append(key)
        return self._data[key]

    def put(self, key, value) -> None:
        if key in self._data:
            self._order.remove(key)
        elif len(self._data) >= self.capacity:
            oldest = self._order.pop(0)
            del self._data[oldest]
        self._data[key] = value
        self._order.append(key)

    def __contains__(self, key) -> bool:
        return key in self._data

    def __len__(self) -> int:
        return len(self._data)
