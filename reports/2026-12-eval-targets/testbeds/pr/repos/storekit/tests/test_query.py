import sqlite3

import pytest

from storekit.query import build_select, ident


def test_build_select_parts():
    assert build_select("users") == ("SELECT * FROM users", [])
    assert build_select("users", ["id", "name"]) == ("SELECT id, name FROM users", [])
    assert build_select("users", where={"city": "Oslo", "age": 30}, limit=5) == (
        "SELECT * FROM users WHERE city = ? AND age = ? LIMIT ?", ["Oslo", 30, 5])


@pytest.mark.parametrize("name", ["users; DROP TABLE users", "a b", "1abc", "", "name--", 'x"y', None])
def test_names_must_be_identifiers(name):
    with pytest.raises(ValueError):
        ident(name)
    with pytest.raises(ValueError):
        build_select(name)
    with pytest.raises(ValueError):
        build_select("users", [name])
    with pytest.raises(ValueError):
        build_select("users", where={name: 1})


@pytest.mark.parametrize("limit", [-1, "5", 2.5, "1; DROP TABLE users"])
def test_limit_must_be_a_whole_number(limit):
    with pytest.raises(ValueError):
        build_select("users", limit=limit)


def test_the_statement_runs_and_values_are_data():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE users (id INTEGER, name TEXT)")
    db.executemany("INSERT INTO users VALUES (?, ?)", [(1, "ann"), (2, "bob"), (3, "x' OR '1'='1")])
    sql, params = build_select("users", ["id"], where={"name": "x' OR '1'='1"})
    assert db.execute(sql, params).fetchall() == [(3,)]
