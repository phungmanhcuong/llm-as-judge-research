from storekit.kv import KVStore


def test_renaming_a_key_to_itself_keeps_it():
    store = KVStore()
    store.put("a", "1")
    store.rename("a", "a")
    assert store.get("a") == "1" and len(store) == 1
