from seqkit.cache import TTLCache


def test_an_entry_is_gone_at_age_ttl():
    now = [50.0]
    cache = TTLCache(10, clock=lambda: now[0])
    cache.put("a", 1)
    now[0] = 60.0
    assert cache.get("a") is None


def test_ttl_zero_caches_nothing():
    cache = TTLCache(0, clock=lambda: 7.0)
    cache.put("a", 1)
    assert cache.get("a") is None
