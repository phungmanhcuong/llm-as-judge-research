import pytest

from storekit.kv import KVStore


def test_a_value_that_is_not_a_number_is_refused_and_kept():
    store = KVStore()
    store.put("name", "ann")
    with pytest.raises(ValueError):
        store.incr("name")
    assert store.get("name") == "ann"
