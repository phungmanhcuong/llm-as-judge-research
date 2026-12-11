from seqkit.cache import LRUCache


def test_writing_an_existing_key_makes_it_the_most_recent():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("a", 10)
    cache.put("c", 3)
    assert "a" in cache and "b" not in cache and cache.get("a") == 10
