import pytest

from storekit.kv import KVStore


@pytest.fixture
def store():
    return KVStore()


def test_put_get_and_replace(store):
    store.put("a", "1")
    store.put("a", "2")
    assert store.get("a") == "2" and len(store) == 1
    assert store.get("missing") is None and store.get("missing", "x") == "x"


def test_delete_tells_whether_the_key_was_there(store):
    store.put("a", "1")
    assert store.delete("a") is True and store.delete("a") is False and len(store) == 0


def test_keys_are_sorted(store):
    for key in ("b", "c", "a"):
        store.put(key, key.upper())
    assert store.keys() == ["a", "b", "c"]


def test_values_with_quotes_are_stored_as_they_are(store):
    store.put("o'brien", "it's; DROP TABLE kv;--")
    assert store.get("o'brien") == "it's; DROP TABLE kv;--" and len(store) == 1


def test_a_file_store_keeps_its_data(tmp_path):
    path = str(tmp_path / "kv.db")
    KVStore(path).put("a", "1")
    assert KVStore(path).get("a") == "1"
