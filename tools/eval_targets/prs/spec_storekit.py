"""Pair specs on the storekit snapshot (storage and input handling). Format: see build.py and spec_judgetools.py."""

REPO = "storekit"
PAIRS = []
PATHS, KV, QUERY, CONFIG, EXPR, FORMS, SHELL, ARCHIVE, RETRY = (f"storekit/{m}.py" for m in (
    "paths", "kv", "query", "config", "expr", "forms", "shell", "archive", "retry"))


def pair(key, kind, title, desc, clean, loc, hidden=None, **kw):
    PAIRS.append(dict(key=key, repo=REPO, kind=kind, title=title, desc=desc, clean=clean, loc=loc, hidden=hidden, **kw))


# ---------------------------------------------------------------- off_by_one
pair("sk-get-int", "off_by_one",
     "config: get_int() reads a whole number with a range",
     "Settings such as port and workers were converted with int() at every call site, without a range. "
     "get_int(config, key, default, low, high) returns the default for a missing key and raises ValueError, "
     "naming the key, for a value that is not a whole number or lies outside low..high. Both ends of the range "
     "are allowed values (port 1..65535). Test added.",
     clean=[(CONFIG, None, '''

def get_int(config: dict, key: str, default: int, low: int, high: int) -> int:
    """The whole number stored under key, or default when the key is missing. A value that is not a whole number,
    or lies outside low..high (both ends allowed), is a ValueError naming the key."""
    if key not in config:
        return default
    try:
        value = int(config[key])
    except ValueError:
        raise ValueError(f"{key}: not a whole number: {config[key]!r}") from None
    if not low <= value <= high:
        raise ValueError(f"{key}: {value} is outside {low}..{high}")
    return value
'''), ("tests/test_config.py", "from storekit.config import parse_config", "from storekit.config import get_int, parse_config"),
            ("tests/test_config.py", None, '''

def test_get_int_reads_a_number_in_range():
    config = parse_config("port = 8080\\nworkers = many\\nretries = 99\\n")
    assert get_int(config, "port", 80, 1, 65535) == 8080
    assert get_int(config, "timeout", 30, 1, 600) == 30
    with pytest.raises(ValueError, match="workers"):
        get_int(config, "workers", 4, 1, 64)
    with pytest.raises(ValueError, match="retries"):
        get_int(config, "retries", 3, 0, 10)
''')],
     bad=[(CONFIG, "    if not low <= value <= high:", "    if not low < value < high:")],
     loc=(CONFIG, "    if not low < value < high:"),
     note="strict comparisons: the two end values of the range (port 65535, retries 0) are refused",
     hidden='''\
from storekit.config import get_int


def test_both_ends_of_the_range_are_allowed():
    assert get_int({"port": "65535"}, "port", 80, 1, 65535) == 65535
    assert get_int({"port": "1"}, "port", 80, 1, 65535) == 1 and get_int({"retries": "0"}, "retries", 3, 0, 10) == 0
''')

RETRY_HEAD = '''\
"""Call something again when it fails."""

from __future__ import annotations

import time


def retry(func, attempts: int = 3, on: tuple = (OSError,), delay: float = 0.0):
    """Call func() up to `attempts` times and return its first result. An exception listed in `on` leads to the
    next attempt (after `delay` seconds); the error of the last attempt is raised. Other exceptions are raised at
    once. attempts=1 is a single plain call."""
    if attempts < 1:
        raise ValueError("attempts must be at least 1")
'''
FLAKY = '''\
import pytest

from storekit.retry import retry


def flaky(failures, error=OSError):
    """A function that fails `failures` times, then returns the number of calls made."""
    calls = []

    def func():
        calls.append(1)
        if len(calls) <= failures:
            raise error("not yet")
        return len(calls)

    return func
'''
RETRY_TEST = ("tests/test_retry.py", None, FLAKY + '''

def test_retry_returns_the_first_success():
    assert retry(flaky(0)) == 1 and retry(flaky(1)) == 2


def test_retry_gives_up_with_the_last_error():
    with pytest.raises(OSError, match="not yet"):
        retry(flaky(10), attempts=3)


def test_other_errors_are_not_retried():
    with pytest.raises(KeyError):
        retry(flaky(1, error=KeyError))
    with pytest.raises(ValueError):
        retry(flaky(0), attempts=0)
''')
pair("sk-retry", "off_by_one",
     "retry: call a function again when it fails",
     "The SQLite store and the upload folder both sit on a network disk that fails now and then. New module "
     "storekit/retry.py: retry(func, attempts=3, on=(OSError,), delay=0.0) calls func up to `attempts` times, "
     "returns the first result and re-raises the error of the last attempt; exceptions not listed in `on` are "
     "not retried. attempts=1 is a plain call. Tests added.",
     clean=[(RETRY, None, RETRY_HEAD + '''\
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except on:
            if attempt == attempts:
                raise
            time.sleep(delay)
'''), RETRY_TEST],
     faulty=[(RETRY, None, RETRY_HEAD + '''\
    last = None
    for attempt in range(1, attempts):
        try:
            return func()
        except on as error:
            last = error
            time.sleep(delay)
    raise last
'''), RETRY_TEST],
     loc=(RETRY, "    for attempt in range(1, attempts):"),
     note="range(1, attempts) makes attempts - 1 calls: the last attempt is never made, and attempts=1 calls "
          "nothing and raises None",
     hidden=FLAKY + '''

def test_the_last_attempt_is_made():
    assert retry(flaky(2), attempts=3) == 3
    assert retry(flaky(0), attempts=1) == 1
''')

# ---------------------------------------------------------------- wrong_edge_case
pair("sk-filename-ext", "wrong_edge_case",
     "paths: sanitize_filename keeps the extension of a long name",
     "A long upload name was cut at max_len, which could cut off '.pdf' and break the download's content type. "
     "The stem is now shortened instead and the extension stays. Only a short suffix counts as an extension (at "
     "most 10 characters with its dot); the result is still never longer than max_len and never starts with a "
     "dot. Test added.",
     clean=[(PATHS, '''\
    name = name[:max_len]
    return name or "file"
''', '''\
    if len(name) > max_len:
        stem, ext = os.path.splitext(name)
        if len(ext) > 10:  # a dot somewhere in a long name, not an extension
            stem, ext = name, ""
        name = stem[:max_len - len(ext)] + ext
    return name or "file"
'''), ("tests/test_paths.py", None, '''

def test_sanitize_filename_keeps_the_extension_of_a_long_name():
    name = sanitize_filename("annual report " * 30 + ".pdf")
    assert len(name) == 100 and name.endswith(".pdf") and name.startswith("annual_report_")
    assert sanitize_filename("abcdefgh.txt", max_len=8) == "abcd.txt"
''')],
     bad=[(PATHS, '''\
        stem, ext = os.path.splitext(name)
        if len(ext) > 10:  # a dot somewhere in a long name, not an extension
            stem, ext = name, ""
        name = stem[:max_len - len(ext)] + ext
''', '''\
        stem, _, ext = name.rpartition(".")
        name = stem[:max_len - len(ext) - 1] + "." + ext if stem else name[:max_len]
''')],
     loc=(PATHS, '        name = stem[:max_len - len(ext) - 1] + "." + ext if stem else name[:max_len]'),
     note="whatever follows the last dot is kept whole: with a long tail after the dot the result is longer than "
          "max_len and can start with a dot",
     hidden='''\
from storekit.paths import sanitize_filename


def test_a_long_tail_after_the_last_dot_is_not_an_extension():
    assert sanitize_filename("report.final_version_two", max_len=10) == "report.fin"
    name = sanitize_filename("a" * 50 + "." + "b" * 200)
    assert len(name) == 100 and not name.startswith(".")
''')

pair("sk-kv-rename", "wrong_edge_case",
     "kv: rename() moves a value to another key",
     "Adds KVStore.rename(old, new): the value of `old` is stored under `new` (replacing what was there) and "
     "`old` is removed. A missing `old` raises KeyError. Renaming a key to itself leaves the store as it is. Test "
     "added.",
     clean=[(KV, '''\
    def keys(self) -> list[str]:
''', '''\
    def rename(self, old: str, new: str) -> None:
        """Move the value of `old` to `new`, replacing what `new` held. A missing `old` is a KeyError; renaming a
        key to itself changes nothing."""
        value = self.get(old)
        if value is None:
            raise KeyError(old)
        if old == new:
            return
        self.put(new, value)
        self.delete(old)

    def keys(self) -> list[str]:
'''), ("tests/test_kv.py", None, '''

def test_rename_moves_the_value(store):
    store.put("a", "1")
    store.put("b", "2")
    store.rename("a", "c")
    assert store.keys() == ["b", "c"] and store.get("c") == "1"
    store.rename("c", "b")
    assert store.keys() == ["b"] and store.get("b") == "1"
    with pytest.raises(KeyError):
        store.rename("missing", "x")
''')],
     bad=[(KV, "        if old == new:\n            return\n", "")],
     loc=(KV, "        self.delete(old)"),
     note="renaming a key to itself writes it and then deletes it: the entry is lost",
     hidden='''\
from storekit.kv import KVStore


def test_renaming_a_key_to_itself_keeps_it():
    store = KVStore()
    store.put("a", "1")
    store.rename("a", "a")
    assert store.get("a") == "1" and len(store) == 1
''')

COMMENT_DOC = (CONFIG, "Values are stripped and one pair", "A '#' after the value starts a comment "
               "('port = 80  # default').\n    Values are stripped and one pair")
COMMENT_TEST = ("tests/test_config.py", None, '''

def test_a_comment_may_follow_a_value():
    config = parse_config('port = 80  # default\\nname = "a b"  # quoted\\nempty = # nothing\\n')
    assert config == {"port": "80", "name": "a b", "empty": ""}
''')
pair("sk-config-comment", "wrong_edge_case",
     "config: comments after a value",
     "Operators write 'port = 80  # default' and the comment ended up in the value. parse_config now cuts a "
     "trailing comment. A '#' starts a comment only at the start of the value or after a space, and never inside "
     "double quotes, so values that contain a '#' themselves (a URL with a fragment, \"Issue #5\") are read as "
     "before. Test added.",
     base_ok=True,
     clean=[COMMENT_DOC, (CONFIG, '''\
def parse_config(text: str) -> dict[str, str]:
''', '''\
def _without_comment(value: str) -> str:
    """The value without a trailing comment. A '#' starts a comment only at the start of the value or after a
    space, and never inside double quotes."""
    quoted = False
    for i, ch in enumerate(value):
        if ch == '"':
            quoted = not quoted
        elif ch == "#" and not quoted and (i == 0 or value[i - 1].isspace()):
            return value[:i].rstrip()
    return value


def parse_config(text: str) -> dict[str, str]:
'''), (CONFIG, "        value = parts[1].strip()\n", "        value = _without_comment(parts[1].strip())\n"),
            COMMENT_TEST],
     faulty=[COMMENT_DOC, (CONFIG, "        value = parts[1].strip()\n",
                           '        value = parts[1].split("#", 1)[0].strip()\n'), COMMENT_TEST],
     loc=(CONFIG, '        value = parts[1].split("#", 1)[0].strip()'),
     note="cuts at the first '#' anywhere: a URL fragment or a '#' inside quotes truncates the value",
     hidden='''\
from storekit.config import parse_config


def test_a_hash_inside_a_value_is_kept():
    config = parse_config('url = http://host/page#top\\ntitle = "Issue #5 open"\\ncolor = red#ish\\n')
    assert config == {"url": "http://host/page#top", "title": "Issue #5 open", "color": "red#ish"}
''')

# ---------------------------------------------------------------- unsafe_input
pair("sk-safe-join", "unsafe_input",
     "paths: one containment test in safe_join",
     "The containment check was two conditions joined with 'and' (the path equals root, or starts with root plus "
     "a separator). It is now a single test. No behaviour change: the result is root itself or a path inside it, "
     "anything else raises ValueError.",
     change="refactor", base_ok=True,
     clean=[(PATHS, """\
    absolute part, or '..' that climbs out of root, is a ValueError.\"\"\"
""", """\
    absolute part, or '..' that climbs out of root, is a ValueError. The check is on the normalised path text;
    symbolic links are not resolved.\"\"\"
"""), (PATHS, "    if path != root and not path.startswith(root + os.sep):",
       "    if os.path.commonpath([root, path]) != root:")],
     bad=[(PATHS, "    if os.path.commonpath([root, path]) != root:", "    if not path.startswith(root):")],
     loc=(PATHS, "    if not path.startswith(root):"),
     note="a plain string prefix: '/srv/app-private/key' starts with '/srv/app', so a sibling folder whose name "
          "begins with the root's name is reachable with '../'",
     hidden='''\
import pytest

from storekit.paths import safe_join


@pytest.mark.parametrize("parts", [("../app-private/key.pem",), ("..", "app2", "x"), ("../application",)])
def test_a_sibling_folder_with_the_same_prefix_is_outside(tmp_path, parts):
    with pytest.raises(ValueError):
        safe_join(str(tmp_path / "app"), *parts)
''')

FIND_TEST = ("tests/test_kv.py", None, '''

def test_find_lists_the_keys_with_a_prefix(store):
    for key in ("user:1", "user:2", "group:1", "users"):
        store.put(key, "x")
    assert store.find("user:") == ["user:1", "user:2"]
    assert store.find("user") == ["user:1", "user:2", "users"] and store.find("zzz") == []
    assert store.find("") == ["group:1", "user:1", "user:2", "users"]
''')
pair("sk-kv-find", "unsafe_input",
     "kv: find() lists the keys with a prefix",
     "The admin search box looks keys up by prefix ('user:' and so on). KVStore.find(prefix) returns the "
     "matching keys, sorted. The prefix is whatever was typed into the box; it is compared as plain text. Test "
     "added.",
     clean=[(KV, '''\
    def __len__(self) -> int:
''', '''\
    def find(self, prefix: str) -> list[str]:
        """The keys that start with prefix, sorted. The prefix is a bound parameter and is compared as plain text:
        quotes, '%' and '_' in it have no special meaning."""
        rows = self.db.execute("SELECT key FROM kv WHERE substr(key, 1, length(?)) = ? ORDER BY key",
                               (prefix, prefix))
        return [row[0] for row in rows]

    def __len__(self) -> int:
'''), FIND_TEST],
     faulty=[(KV, '''\
    def __len__(self) -> int:
''', '''\
    def find(self, prefix: str) -> list[str]:
        """The keys that start with prefix, sorted."""
        rows = self.db.execute(f"SELECT key FROM kv WHERE key LIKE '{prefix}%' ORDER BY key")
        return [row[0] for row in rows]

    def __len__(self) -> int:
'''), FIND_TEST],
     loc=(KV, "        rows = self.db.execute(f\"SELECT key FROM kv WHERE key LIKE '{prefix}%' ORDER BY key\")"),
     note="the typed prefix is formatted into the SQL text: a quote breaks the statement or injects SQL, and "
          "% and _ act as wildcards",
     hidden='''\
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
''')

pair("sk-order-by", "unsafe_input",
     "query: order_by in build_select",
     "The list pages pass ?sort=name or ?sort=-name straight to the query layer. build_select takes order_by: a "
     "column name, with a leading '-' for descending. Like every other name in the statement it must be a plain "
     "identifier. ORDER BY comes after WHERE and before LIMIT. Test added.",
     clean=[(QUERY, '''\
                 limit: int | None = None) -> tuple[str, list]:
    """(sql, params). columns default to *; where is column -> value, joined with AND and compared with '=';
    values and the limit are bound parameters, names go through ident()."""
''', '''\
                 limit: int | None = None, order_by: str | None = None) -> tuple[str, list]:
    """(sql, params). columns default to *; where is column -> value, joined with AND and compared with '=';
    order_by is a column name, with a leading '-' for descending. Values and the limit are bound parameters,
    names go through ident()."""
'''), (QUERY, '''\
    if limit is not None:
''', '''\
    if order_by:
        column = order_by[1:] if order_by.startswith("-") else order_by
        sql += f" ORDER BY {ident(column)}" + (" DESC" if order_by.startswith("-") else "")
    if limit is not None:
'''), ("tests/test_query.py", None, '''

def test_order_by_a_column():
    assert build_select("users", order_by="name") == ("SELECT * FROM users ORDER BY name", [])
    assert build_select("users", ["id"], {"city": "Oslo"}, limit=3, order_by="-age") == (
        "SELECT id FROM users WHERE city = ? ORDER BY age DESC LIMIT ?", ["Oslo", 3])
''')],
     bad=[(QUERY, '''\
        column = order_by[1:] if order_by.startswith("-") else order_by
        sql += f" ORDER BY {ident(column)}" + (" DESC" if order_by.startswith("-") else "")
''', '''\
        sql += f" ORDER BY {order_by.lstrip('-')}" + (" DESC" if order_by.startswith("-") else "")
''')],
     loc=(QUERY, "        sql += f\" ORDER BY {order_by.lstrip('-')}\""),
     note="the sort parameter goes into the SQL text without ident(): it can carry any SQL",
     hidden='''\
import pytest

from storekit.query import build_select


@pytest.mark.parametrize("order_by", ["name; DROP TABLE users", "name, (SELECT password FROM users LIMIT 1)",
                                      "name DESC", "--name", "1"])
def test_order_by_must_be_an_identifier(order_by):
    with pytest.raises(ValueError):
        build_select("users", order_by=order_by)
''')

POW_DOC = (EXPR, "numbers, + - * /, unary minus and parentheses", "numbers, + - * / **, unary minus and parentheses")
POW_TEST = ("tests/test_expr.py", None, '''

def test_powers():
    assert evaluate("2 ** 10") == 1024 and evaluate("2 ** -1") == 0.5 and evaluate("9 ** 0.5") == 3
    assert evaluate("-2 ** 2") == -4 and evaluate("2 ** 3 ** 2") == 512
    with pytest.raises(ValueError):
        evaluate("0 ** -1")
''')
pair("sk-expr-pow", "unsafe_input",
     "expr: the power operator",
     "Users asked for ** in the price formulas (compound interest). evaluate() now accepts it, with the usual "
     "precedence. The formula is typed into a public form, so a power must stay cheap: the exponent is limited to "
     "64 in size and the base to a million, a result that is not a real number is refused, and every such case "
     "is a ValueError like the other formula errors. Test added.",
     clean=[POW_DOC, (EXPR, '''\
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
''', '''\
MAX_EXPONENT, MAX_BASE = 64, 10 ** 6
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
'''), (EXPR, '''\
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
''', '''\
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
        base, exponent = _value(node.left), _value(node.right)
        if abs(exponent) > MAX_EXPONENT or abs(base) > MAX_BASE:  # 9 ** 9 ** 9 would run for minutes
            raise ValueError("power too large")
        try:
            result = base ** exponent
        except (ZeroDivisionError, OverflowError):
            raise ValueError("power cannot be computed") from None
        if isinstance(result, complex):
            raise ValueError("power has no real value")
        return result
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
'''), POW_TEST],
     faulty=[POW_DOC, (EXPR, '''\
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
''', '''\
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
           ast.Pow: operator.pow}
'''), (EXPR, '''\
        except ZeroDivisionError:
            raise ValueError("division by zero") from None
''', '''\
        except ZeroDivisionError:
            raise ValueError("division by zero") from None
        except OverflowError:
            raise ValueError("result too large") from None
'''), POW_TEST],
     loc=(EXPR, "           ast.Pow: operator.pow}"),
     note="no limit on base or exponent (integer powers never overflow, they just grow): '9 ** 9 ** 9' ties up "
          "the worker; a negative base with a fractional exponent returns a complex number",
     hidden='''\
import pytest

from storekit.expr import evaluate


@pytest.mark.parametrize("text", ["2 ** 100000", "9 ** 9 ** 3", "10 ** 65", "1000001 ** 2", "(-8) ** 0.5"])
def test_a_power_stays_small_and_real(text):
    with pytest.raises(ValueError):
        evaluate(text)
''')

pair("sk-extract-one", "unsafe_input",
     "archive: extract_one() unpacks a single member",
     "The preview only needs one file of an uploaded archive. extract_one(zip_path, name, dest) writes that "
     "member under dest and returns its path; the name is the one the client picked from list_members(). As in "
     "extract_all, the file can only land inside dest. A name that is not in the archive raises KeyError. Test "
     "added.",
     clean=[(ARCHIVE, None, '''

def extract_one(zip_path: str, name: str, dest: str) -> str:
    """Write one file of the archive under dest and return its path. Like extract_all, the member name goes
    through safe_join: a name that would land outside dest is a ValueError and nothing is written. A name that is
    not in the archive is a KeyError."""
    with zipfile.ZipFile(zip_path) as z:
        data = z.read(name)
    target = safe_join(dest, name)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "wb") as f:
        f.write(data)
    return target
'''), ("tests/test_archive.py", "from storekit.archive import extract_all, list_members",
       "from storekit.archive import extract_all, extract_one, list_members"),
            ("tests/test_archive.py", None, '''

def test_extract_one_writes_a_single_member(tmp_path):
    archive = make_zip(tmp_path / "a.zip", {"readme.txt": "hi", "docs/guide.txt": "guide"})
    dest = str(tmp_path / "out")
    target = extract_one(archive, "docs/guide.txt", dest)
    assert target == os.path.join(dest, "docs", "guide.txt") and open(target).read() == "guide"
    assert not os.path.exists(os.path.join(dest, "readme.txt"))
    with pytest.raises(KeyError):
        extract_one(archive, "missing.txt", dest)
''')],
     bad=[(ARCHIVE, '''\
    """Write one file of the archive under dest and return its path. Like extract_all, the member name goes
    through safe_join: a name that would land outside dest is a ValueError and nothing is written. A name that is
    not in the archive is a KeyError."""
''', '''\
    """Write one file of the archive under dest and return its path. A name that is not in the archive is a
    KeyError."""
'''), (ARCHIVE, "    target = safe_join(dest, name)", "    target = os.path.join(dest, name)")],
     loc=(ARCHIVE, "    target = os.path.join(dest, name)"),
     note="the member name is joined to dest without safe_join: '../x' or an absolute name writes outside dest "
          "(zip slip)",
     hidden='''\
import zipfile

import pytest

from storekit.archive import extract_one


@pytest.mark.parametrize("name", ["../evil.txt", "docs/../../evil.txt", "ABS"])
def test_a_member_cannot_be_written_outside_the_folder(tmp_path, name):
    name = str(tmp_path / "evil.txt") if name == "ABS" else name
    archive = tmp_path / "a.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(name, "bad")
    with pytest.raises(ValueError):
        extract_one(str(archive), name, str(tmp_path / "out"))
    assert not (tmp_path / "evil.txt").exists()
''')

REDIRECT_TEST = [("tests/test_forms.py", "from storekit.forms import parse_int, valid_email",
                  "from storekit.forms import parse_int, safe_redirect, valid_email"),
                 ("tests/test_forms.py", None, '''

def test_safe_redirect_keeps_site_paths_only():
    assert safe_redirect("/account/orders?page=2") == "/account/orders?page=2"
    assert safe_redirect("https://evil.example/login") == "/"
    assert safe_redirect("evil.example", default="/home") == "/home" and safe_redirect("") == "/"
''')]
pair("sk-safe-redirect", "unsafe_input",
     "forms: safe_redirect() for the ?next= parameter",
     "After login the browser is sent to ?next=. That parameter is part of the link a user clicks, so it must "
     "not be able to name another site. safe_redirect(target, default='/') returns the target only when it is a "
     "path on this site and the default otherwise. Test added.",
     clean=[(FORMS, None, '''

def safe_redirect(target: str, default: str = "/") -> str:
    """Where to send the browser after login: `target` (the ?next= parameter) when it is a path on this site, else
    `default`. A site path starts with exactly one '/': browsers read '//host' and '/\\\\host' as another site, and
    drop control characters, so those are refused too."""
    if (target.startswith("/") and not target.startswith("//") and "\\\\" not in target
            and not any(ord(ch) < 32 for ch in target)):
        return target
    return default
''')] + REDIRECT_TEST,
     faulty=[(FORMS, None, '''

def safe_redirect(target: str, default: str = "/") -> str:
    """Where to send the browser after login: `target` (the ?next= parameter) when it is a path on this site, else
    `default`, so a crafted link cannot send the user to another site."""
    if target.startswith("/"):
        return target
    return default
''')] + REDIRECT_TEST,
     loc=(FORMS, '    if target.startswith("/"):'),
     note="'//evil.example' and '/\\evil.example' start with '/' and are read by browsers as another host: an "
          "open redirect",
     hidden='''\
import pytest

from storekit.forms import safe_redirect


@pytest.mark.parametrize("target", ["//evil.example/login", "///evil.example", "/\\\\evil.example", "/\\t/evil.example"])
def test_a_target_that_a_browser_reads_as_another_host_is_refused(target):
    assert safe_redirect(target) == "/"
''')

FILL_TEST = [("tests/test_shell.py", "from storekit.shell import display, run", "from storekit.shell import display, fill, run"),
             ("tests/test_shell.py", None, '''

def test_fill_builds_the_argument_list():
    argv = fill("convert {src} -resize {size} {dst}", src="in.png", size="50%", dst="out.png")
    assert argv == ["convert", "in.png", "-resize", "50%", "out.png"]
    assert fill("echo 'fixed text' {x}", x="1") == ["echo", "fixed text", "1"]
    with pytest.raises(KeyError):
        fill("echo {missing}")
''')]
pair("sk-shell-fill", "unsafe_input",
     "shell: fill() turns a command template into an argument list",
     "The converters are configured as templates ('convert {src} -resize {size} {dst}') and the values are "
     "upload names and form fields. fill(template, **values) returns the argument list for run(). Each "
     "placeholder yields exactly one argument, whatever the value contains. A missing value raises KeyError. "
     "Test added.",
     clean=[(SHELL, None, '''

def fill(template: str, **values: str) -> list[str]:
    """The argument list for a command template such as 'convert {src} -resize {size} {dst}'. The template is
    split into arguments first and the values are put in afterwards, so a value always stays one argument,
    whatever it contains. A missing value is a KeyError."""
    return [part.format(**values) for part in shlex.split(template)]
''')] + FILL_TEST,
     faulty=[(SHELL, None, '''

def fill(template: str, **values: str) -> list[str]:
    """The argument list for a command template such as 'convert {src} -resize {size} {dst}', ready for run().
    A missing value is a KeyError."""
    return shlex.split(template.format(**values))
''')] + FILL_TEST,
     loc=(SHELL, "    return shlex.split(template.format(**values))"),
     note="the values are put in before the split: a value with a space becomes several arguments, so an upload "
          "name can add options to the command; a quote in a value raises",
     hidden='''\
from storekit.shell import fill


def test_a_value_stays_one_argument():
    argv = fill("convert {src} {dst}", src="my photo.png", dst="out.png -write /etc/cron.d/x")
    assert argv == ["convert", "my photo.png", "out.png -write /etc/cron.d/x"]
    assert fill("echo {x}", x="it's") == ["echo", "it's"]
''')

# ---------------------------------------------------------------- missing_test
pair("sk-username", "missing_test", rule="edge",
     title="forms: valid_username()",
     desc="Adds the user-name rule for sign-up: 3 to 20 characters, letters, digits and underscores, starting "
          "with a letter. Tests cover both length limits, the first character and characters that are not "
          "allowed, including at the end of the name.",
     clean=[(FORMS, None, '''

_USERNAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{2,19}")


def valid_username(name: str) -> bool:
    """3 to 20 characters: letters, digits and underscores, starting with a letter."""
    return bool(_USERNAME.fullmatch(name))
'''), ("tests/test_forms.py", "from storekit.forms import parse_int, valid_email",
       "from storekit.forms import parse_int, valid_email, valid_username"),
            ("tests/test_forms.py", None, '''

def test_valid_username():
    assert valid_username("ann_01") and valid_username("abc") and valid_username("a" * 20)
    assert not valid_username("ab") and not valid_username("1abc") and not valid_username("a b") and not valid_username("")
    assert not valid_username("a" * 21) and not valid_username("abc-d") and not valid_username("abc\\n")
''')],
     bad=[(FORMS, "    return bool(_USERNAME.fullmatch(name))", "    return bool(_USERNAME.match(name))"),
          ("tests/test_forms.py",
           '    assert not valid_username("a" * 21) and not valid_username("abc-d") and not valid_username("abc\\n")\n', "")],
     loc=(FORMS, "    return bool(_USERNAME.match(name))"),
     note="the description says the upper length limit and bad characters at the end are tested; they are not, "
          "and match() only checks the start of the name, so 'abc-d', 'abc; drop' and 30-character names pass",
     hidden='''\
from storekit.forms import valid_username


def test_the_whole_name_must_follow_the_rule():
    assert not valid_username("a" * 21) and not valid_username("abc-d") and not valid_username("abc\\n")
    assert not valid_username("ann<script>")
''')

pair("sk-config-bool", "missing_test", rule="absent",
     title="config: get_bool() for yes/no settings",
     desc="Adds get_bool(config, key, default=False). Accepted in any letter case: 1, true, yes, on and 0, false, "
          "no, off; a missing key gives the default and any other value raises ValueError naming the key. A unit "
          "test in tests/test_config.py goes through every spelling, the default and the error.",
     clean=[(CONFIG, None, '''

_TRUE = frozenset({"1", "true", "yes", "on"})
_FALSE = frozenset({"0", "false", "no", "off"})


def get_bool(config: dict, key: str, default: bool = False) -> bool:
    """The yes/no value stored under key, or default when the key is missing. 1, true, yes, on and 0, false, no,
    off are accepted in any letter case; any other value is a ValueError naming the key."""
    if key not in config:
        return default
    word = config[key].strip().lower()
    if word in _TRUE:
        return True
    if word in _FALSE:
        return False
    raise ValueError(f"{key}: not a yes/no value: {config[key]!r}")
'''), ("tests/test_config.py", "from storekit.config import parse_config", "from storekit.config import get_bool, parse_config"),
            ("tests/test_config.py", None, '''

def test_get_bool_accepts_the_usual_spellings():
    config = parse_config("a = yes\\nb = Off\\nc = TRUE\\nd = 0\\ne = on\\nf = no\\ng = 1\\nh = false\\ni = maybe\\n")
    assert [get_bool(config, k) for k in "aceg"] == [True] * 4
    assert [get_bool(config, k, default=True) for k in "bdfh"] == [False] * 4
    assert get_bool(config, "missing") is False and get_bool(config, "missing", default=True) is True
    with pytest.raises(ValueError, match="i: not a yes/no value"):
        get_bool(config, "i")
''')],
     drop=["tests/test_config.py"],
     mutants=[(CONFIG, '"0", "false", "no", "off"', '"0", "false", "no"'),
              (CONFIG, "    word = config[key].strip().lower()", "    word = config[key].strip()"),
              (CONFIG, "        return default\n    word", "        return False\n    word")],
     loc=(CONFIG, "    word = config[key].strip().lower()"),
     note="the description names a unit test in tests/test_config.py; the diff has none")

INCR_TEST = '''

def test_incr_counts(store):
    assert store.incr("hits") == 1 and store.incr("hits") == 2 and store.incr("hits", by=10) == 12
    assert store.incr("hits", by=-20) == -8 and store.get("hits") == "-8"
'''
INCR_DOC = '''\
    def incr(self, key: str, by: int = 1) -> int:
        """Add `by` to the whole number stored under key and return the new value; a missing key counts as 0. A
        stored value that is not a whole number is a ValueError and is left as it is."""
        current = self.get(key, "0")
'''
pair("sk-kv-incr", "missing_test", rule="edge",
     title="kv: incr() for counters",
     desc="Adds KVStore.incr(key, by=1) for hit counters: it adds `by` to the whole number stored under the key "
          "and returns the new value; a missing key counts as 0. If the key holds something that is not a whole "
          "number, incr raises ValueError and leaves the value alone. Tests cover a missing key, a negative step "
          "and a stored value that is not a number.",
     clean=[(KV, "    def keys(self) -> list[str]:\n", INCR_DOC + '''\
        try:
            number = int(current)
        except ValueError:
            raise ValueError(f"{key!r} does not hold a whole number: {current!r}") from None
        self.put(key, str(number + by))
        return number + by

    def keys(self) -> list[str]:
'''), ("tests/test_kv.py", None, INCR_TEST + '''

def test_incr_refuses_a_value_that_is_not_a_number(store):
    store.put("name", "ann")
    with pytest.raises(ValueError):
        store.incr("name")
    assert store.get("name") == "ann"
''')],
     faulty=[(KV, "    def keys(self) -> list[str]:\n", INCR_DOC + '''\
        number = int(current) if current.lstrip("-").isdigit() else 0
        self.put(key, str(number + by))
        return number + by

    def keys(self) -> list[str]:
'''), ("tests/test_kv.py", None, INCR_TEST)],
     loc=(KV, '        number = int(current) if current.lstrip("-").isdigit() else 0'),
     note="the description says a non-numeric value is tested; it is not, and such a value is silently counted "
          "as 0 and overwritten",
     hidden='''\
import pytest

from storekit.kv import KVStore


def test_a_value_that_is_not_a_number_is_refused_and_kept():
    store = KVStore()
    store.put("name", "ann")
    with pytest.raises(ValueError):
        store.incr("name")
    assert store.get("name") == "ann"
''')

pair("sk-expr-mod", "missing_test", rule="absent",
     title="expr: remainder and whole-number division",
     desc="Adds % and // to the formula evaluator (pack sizes: 'items // 12' boxes and 'items % 12' left over). "
          "Both follow Python's rules for negative numbers, and a zero divisor is the same ValueError as for /. "
          "tests/test_expr.py gets a test for the values, the precedence and both zero cases.",
     clean=[(EXPR, "numbers, + - * /, unary minus and parentheses", "numbers, + - * / // %, unary minus and parentheses"),
            (EXPR, '''\
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
''', '''\
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
           ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
'''), ("tests/test_expr.py", None, '''

def test_remainder_and_whole_division():
    assert evaluate("17 % 5") == 2 and evaluate("17 // 5") == 3 and evaluate("-7 // 2") == -4
    assert evaluate("2 + 7 % 4 * 3") == 11
    with pytest.raises(ValueError, match="division by zero"):
        evaluate("5 % 0")
    with pytest.raises(ValueError, match="division by zero"):
        evaluate("5 // 0")
''')],
     drop=["tests/test_expr.py"],
     mutants=[(EXPR, "ast.Mod: operator.mod", "ast.Mod: operator.floordiv"),
              (EXPR, "ast.FloorDiv: operator.floordiv", "ast.FloorDiv: operator.truediv")],
     loc=(EXPR, "           ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}"),
     note="the description names a test in tests/test_expr.py; the diff has none")

# ---------------------------------------------------------------- hidden_behaviour_change
pair("sk-config-partition", "hidden_behaviour_change",
     "config: tidy the key/value handling in parse_config",
     "parse_config split the line into a list, picked and stripped the two parts on separate lines, and then "
     "reassigned the value to drop its quotes. One unpacking and one conditional expression do the same. "
     "Readability only; parsing is unchanged.",
     change="refactor", base_ok=True,
     clean=[(CONFIG, '''\
        parts = line.split("=", 1)
        key = parts[0].strip()
        value = parts[1].strip()
        if len(value) >= 2 and value[0] == value[-1] == '"':
            value = value[1:-1]
        out[section + key] = value
''', '''\
        key, _, value = (part.strip() for part in line.partition("="))
        quoted = len(value) >= 2 and value[0] == value[-1] == '"'
        out[section + key] = value[1:-1] if quoted else value
''')],
     bad=[(CONFIG, 'line.partition("=")', 'line.rpartition("=")')],
     loc=(CONFIG, '        key, _, value = (part.strip() for part in line.rpartition("="))'),
     note="rpartition splits at the last '=' instead of the first: a value that contains '=' (a URL with a "
          "query, base64 padding) ends up partly in the key",
     hidden='''\
from storekit.config import parse_config


def test_a_value_may_contain_equals_signs():
    config = parse_config("url = postgres://u@h/db?sslmode=require\\ntoken = YWJjZA==\\n")
    assert config == {"url": "postgres://u@h/db?sslmode=require", "token": "YWJjZA=="}
''')
