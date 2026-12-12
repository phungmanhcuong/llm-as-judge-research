import pytest

from seqkit.cache import LRUCache


def test_the_least_recently_used_entry_is_dropped():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("c", 3)
    assert "a" not in cache and cache.get("b") == 2 and cache.get("c") == 3 and len(cache) == 2


def test_reading_a_key_keeps_it():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    assert cache.get("a") == 1
    cache.put("c", 3)
    assert "a" in cache and "b" not in cache


def test_writing_a_key_again_replaces_the_value():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("a", 5)
    assert cache.get("a") == 5 and len(cache) == 1


def test_missing_key_and_capacity():
    assert LRUCache(1).get("x") is None and LRUCache(1).get("x", 0) == 0
    with pytest.raises(ValueError):
        LRUCache(0)
