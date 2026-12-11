import pytest

from seqkit.ring import RingBuffer


def test_ring_keeps_the_last_items():
    ring = RingBuffer(3)
    for n in range(1, 6):
        ring.append(n)
    assert ring.items() == [3, 4, 5] and len(ring) == 3 and ring.full()


def test_ring_before_it_is_full():
    ring = RingBuffer(3)
    assert ring.items() == [] and not ring.full()
    ring.append("a")
    ring.append("b")
    assert ring.items() == ["a", "b"] and len(ring) == 2


def test_ring_needs_a_size():
    with pytest.raises(ValueError):
        RingBuffer(0)
