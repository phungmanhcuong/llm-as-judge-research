"""A buffer that keeps the last `size` items."""

from __future__ import annotations


class RingBuffer:
    def __init__(self, size: int):
        if size < 1:
            raise ValueError("size must be at least 1")
        self.size = size
        self._slots: list = [None] * size
        self._next = 0  # slot the next item goes to
        self._count = 0

    def append(self, item) -> None:
        self._slots[self._next] = item
        self._next = (self._next + 1) % self.size
        self._count = min(self._count + 1, self.size)

    def items(self) -> list:
        """The kept items, oldest first."""
        start = (self._next - self._count) % self.size
        return [self._slots[(start + i) % self.size] for i in range(self._count)]

    def full(self) -> bool:
        return self._count == self.size

    def __len__(self) -> int:
        return self._count
