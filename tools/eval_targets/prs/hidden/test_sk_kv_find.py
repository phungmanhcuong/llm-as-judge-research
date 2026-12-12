import pytest

from storekit.kv import KVStore


@pytest.fixture
def store():
    s = KVStore()
    for key in ("a", "b", "o'brien:1"):
        s.put(key, "x")
    return s


def test_the_prefix_is_data_not_sql(store):
    assert store.find("' OR 1=1 --") == []
    assert store.find("o'brien") == ["o'brien:1"]


def test_wildcard_characters_are_plain_text(store):
    assert store.find("%") == [] and store.find("_") == []
