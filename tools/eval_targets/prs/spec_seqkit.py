"""Pair specs on the seqkit snapshot (sequence helpers). Format: see build.py and spec_judgetools.py."""

REPO = "seqkit"
PAIRS = []
CHUNK, IV, SEARCH, PAGE, CACHE, RING, RANK, DEDUPE = (f"seqkit/{m}.py" for m in (
    "chunk", "intervals", "search", "paginate", "cache", "ring", "rank", "dedupe"))
FUTURE = "from __future__ import annotations\n"


def pair(key, kind, title, desc, clean, loc, hidden=None, **kw):
    PAIRS.append(dict(key=key, repo=REPO, kind=kind, title=title, desc=desc, clean=clean, loc=loc, hidden=hidden, **kw))


def imp(path, first_def, line):
    """An import line added under the __future__ import of a module."""
    return (path, FUTURE + "\n\n" + first_def, FUTURE + "\n" + line + "\n\n\n" + first_def)


# ---------------------------------------------------------------- off_by_one
pair("sq-page-window", "off_by_one",
     "paginate: window() lists the page links around the current page",
     "The pager shows a few page numbers on each side of the current page. window(number, pages, radius=2) "
     "returns them in order, cut off at page 1 and at the last page. Test added.",
     clean=[(PAGE, None, '''

def window(number: int, pages: int, radius: int = 2) -> list[int]:
    """The page numbers to link around page `number`: up to `radius` pages on each side, kept inside 1..pages."""
    return list(range(max(1, number - radius), min(pages, number + radius) + 1))
'''), ("tests/test_paginate.py", "from seqkit.paginate import page, page_count",
       "from seqkit.paginate import page, page_count, window"),
            ("tests/test_paginate.py", None, '''

def test_window_lists_the_pages_around_the_current_one():
    assert window(5, 10) == [3, 4, 5, 6, 7]
    assert window(1, 10) == [1, 2, 3] and window(2, 10, radius=1) == [1, 2, 3]
    assert window(4, 20, radius=0) == [4]
''')],
     bad=[(PAGE, "min(pages, number + radius) + 1))", "min(pages, number + radius + 1)))")],
     loc=(PAGE, "    return list(range(max(1, number - radius), min(pages, number + radius + 1)))"),
     note="the +1 for the exclusive range end is inside min(): near the end the last page is never listed",
     hidden='''\
from seqkit.paginate import window


def test_the_last_page_is_listed():
    assert window(10, 10) == [8, 9, 10] and window(9, 10) == [7, 8, 9, 10]
    assert window(1, 1) == [1] and window(3, 4, radius=5) == [1, 2, 3, 4]
''')

pair("sq-chunks-pad", "off_by_one",
     "chunk: chunks(pad=...) fills the last piece",
     "Grid layouts need rows of equal length. With `pad`, a short last piece is filled up to n items with the "
     "given value (None is a valid pad value, so the default is a private marker). A sequence that divides "
     "evenly gets no padding. Test added.",
     clean=[(CHUNK, '''\
def chunks(seq, n: int) -> list[list]:
    """Consecutive pieces of n items; the last one may be shorter."""
    if n < 1:
        raise ValueError("n must be at least 1")
    return [list(seq[i:i + n]) for i in range(0, len(seq), n)]
''', '''\
_NO_PAD = object()


def chunks(seq, n: int, pad=_NO_PAD) -> list[list]:
    """Consecutive pieces of n items; the last one may be shorter. With pad, a short last piece is filled up to n
    items with that value, so every piece has the same length."""
    if n < 1:
        raise ValueError("n must be at least 1")
    out = [list(seq[i:i + n]) for i in range(0, len(seq), n)]
    if pad is not _NO_PAD and out:
        out[-1] += [pad] * (-len(seq) % n)
    return out
'''), ("tests/test_chunk.py", None, '''

def test_chunks_can_pad_the_last_piece():
    assert chunks([1, 2, 3], 2, pad=0) == [[1, 2], [3, 0]]
    assert chunks([1, 2, 3, 4, 5, 6, 7], 3, pad=None) == [[1, 2, 3], [4, 5, 6], [7, None, None]]
    assert chunks([], 2, pad=0) == []
''')],
     bad=[(CHUNK, "        out[-1] += [pad] * (-len(seq) % n)", "        out[-1] += [pad] * (n - len(seq) % n)")],
     loc=(CHUNK, "        out[-1] += [pad] * (n - len(seq) % n)"),
     note="n - len % n is n, not 0, when the sequence divides evenly: a full last piece gets n pad values",
     hidden='''\
from seqkit.chunk import chunks


def test_a_full_last_piece_gets_no_padding():
    assert chunks([1, 2, 3, 4], 2, pad=0) == [[1, 2], [3, 4]]
    assert chunks("abc", 3, pad="-") == [["a", "b", "c"]]
''')

pair("sq-ttl-expiry", "off_by_one",
     "cache: TTLCache, entries that expire",
     "Adds TTLCache(ttl, clock=time.monotonic) beside LRUCache. An entry is served while it is younger than ttl "
     "seconds; from age == ttl on it is gone (so ttl=0 caches nothing, which is how the cache is switched off in "
     "tests). Expired entries are removed when they are read. The clock is a parameter so tests do not sleep. "
     "Test added.",
     clean=[imp(CACHE, "class LRUCache", "import time"), (CACHE, None, '''

class TTLCache:
    """Entries that expire. An entry is served while it is younger than `ttl` seconds; from age == ttl on it is
    gone, so ttl=0 caches nothing. clock returns seconds (time.monotonic by default)."""

    def __init__(self, ttl: float, clock=time.monotonic):
        if ttl < 0:
            raise ValueError("ttl must not be negative")
        self.ttl = ttl
        self._clock = clock
        self._data: dict = {}  # key -> (value, time stored)

    def put(self, key, value) -> None:
        self._data[key] = (value, self._clock())

    def get(self, key, default=None):
        if key not in self._data:
            return default
        value, stored = self._data[key]
        if self._clock() - stored >= self.ttl:
            del self._data[key]
            return default
        return value
'''), ("tests/test_cache.py", "from seqkit.cache import LRUCache", "from seqkit.cache import LRUCache, TTLCache"),
            ("tests/test_cache.py", None, '''

def test_ttl_cache_forgets_old_entries():
    now = [100.0]
    cache = TTLCache(10, clock=lambda: now[0])
    cache.put("a", 1)
    now[0] = 109.0
    assert cache.get("a") == 1
    now[0] = 111.0
    assert cache.get("a") is None and cache.get("a", "gone") == "gone"
    with pytest.raises(ValueError):
        TTLCache(-1)
''')],
     bad=[(CACHE, "        if self._clock() - stored >= self.ttl:", "        if self._clock() - stored > self.ttl:")],
     loc=(CACHE, "        if self._clock() - stored > self.ttl:"),
     note="> instead of >=: an entry of age exactly ttl is still served, and ttl=0 caches within the same tick",
     hidden='''\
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
''')

pair("sq-count-range", "off_by_one",
     "search: count_in_range() counts the items between two values",
     "Adds count_in_range(xs, low, high) for sorted lists: the number of items in the closed range low..high "
     "(both ends count), found with two binary searches instead of a scan. An empty or reversed range counts 0. "
     "Test added.",
     clean=[imp(SEARCH, "def find_first", "import bisect"), (SEARCH, None, '''

def count_in_range(xs: list, low, high) -> int:
    """How many items of the sorted list xs lie in the closed range low..high (both ends count)."""
    if high < low:
        return 0
    return bisect.bisect_right(xs, high) - bisect.bisect_left(xs, low)
'''), ("tests/test_search.py", "from seqkit.search import find_first, insert_sorted",
       "from seqkit.search import count_in_range, find_first, insert_sorted"),
            ("tests/test_search.py", None, '''

def test_count_in_range_counts_between_two_values():
    xs = [1, 3, 5, 7, 9]
    assert count_in_range(xs, 2, 8) == 3 and count_in_range(xs, 3, 8) == 3
    assert count_in_range(xs, 10, 20) == 0 and count_in_range(xs, 4, 4) == 0 and count_in_range(xs, 8, 2) == 0
    assert count_in_range([], 0, 1) == 0
''')],
     bad=[(SEARCH, "    return bisect.bisect_right(xs, high) - bisect.bisect_left(xs, low)",
           "    return bisect.bisect_left(xs, high) - bisect.bisect_left(xs, low)")],
     loc=(SEARCH, "    return bisect.bisect_left(xs, high) - bisect.bisect_left(xs, low)"),
     note="bisect_left for the upper end: items equal to `high` are not counted",
     hidden='''\
from seqkit.search import count_in_range


def test_items_equal_to_the_upper_end_count():
    xs = [1, 3, 5, 7, 9]
    assert count_in_range(xs, 3, 7) == 3 and count_in_range(xs, 9, 9) == 1
    assert count_in_range([1, 2, 2, 2, 3], 2, 2) == 3
''')

# ---------------------------------------------------------------- wrong_edge_case
pair("sq-gaps", "wrong_edge_case",
     "intervals: gaps() gives the uncovered parts of a range",
     "For the booking view: gaps(intervals, low, high) returns the parts of low..high that no interval covers, "
     "as sorted (start, end) pairs. Intervals are merged first and clipped to the range; with no interval inside "
     "the range the whole range is one gap. Test added.",
     clean=[(IV, None, '''

def gaps(intervals, low, high) -> list[tuple]:
    """The parts of low..high that no interval covers, as sorted (start, end) pairs. With no interval inside the
    range, the whole range is one gap."""
    inside = [(max(a, low), min(b, high)) for a, b in merge(intervals) if b >= low and a <= high]
    if not inside:
        return [(low, high)] if low < high else []
    out = []
    if inside[0][0] > low:
        out.append((low, inside[0][0]))
    out += [(end, start) for (_, end), (start, _) in zip(inside, inside[1:])]
    if inside[-1][1] < high:
        out.append((inside[-1][1], high))
    return out
'''), ("tests/test_intervals.py", "from seqkit.intervals import merge, overlaps, total_length",
       "from seqkit.intervals import gaps, merge, overlaps, total_length"),
            ("tests/test_intervals.py", None, '''

def test_gaps_are_the_uncovered_parts_of_a_range():
    assert gaps([(2, 4), (6, 8)], 0, 10) == [(0, 2), (4, 6), (8, 10)]
    assert gaps([(0, 3), (2, 10)], 0, 10) == []
    assert gaps([(-5, 2), (9, 20)], 0, 10) == [(2, 9)]
''')],
     bad=[(IV, '''\
    if not inside:
        return [(low, high)] if low < high else []
    out = []
''', '''\
    out = []
''')],
     loc=(IV, "    if inside[0][0] > low:"),
     note="no interval inside the range (an empty list, or all outside): IndexError instead of the whole range",
     hidden='''\
from seqkit.intervals import gaps


def test_no_interval_in_the_range_is_one_gap():
    assert gaps([], 0, 10) == [(0, 10)]
    assert gaps([(20, 30)], 0, 10) == [(0, 10)]
''')

pair("sq-percentile", "wrong_edge_case",
     "rank: percentile() with linear interpolation",
     "Adds percentile(values, q) for q in 0..100, interpolating linearly between the two nearest sorted values "
     "(the method spreadsheets use): 0 is the minimum, 50 the median, 100 the maximum; a single value is every "
     "percentile of itself. No values or a q outside 0..100 raise ValueError. Test added.",
     clean=[(RANK, None, '''

def percentile(values, q: float) -> float:
    """The q-th percentile (0..100) with linear interpolation between the two nearest values: 0 is the minimum,
    50 the median, 100 the maximum. No values, or q outside 0..100, is a ValueError."""
    xs = sorted(values)
    if not xs or not 0 <= q <= 100:
        raise ValueError("percentile needs values and 0 <= q <= 100")
    pos = (len(xs) - 1) * q / 100
    low = int(pos)
    high = min(low + 1, len(xs) - 1)
    return xs[low] + (xs[high] - xs[low]) * (pos - low)
'''), ("tests/test_rank.py", "from seqkit.rank import dense_rank, median, top_k",
       "from seqkit.rank import dense_rank, median, percentile, top_k"),
            ("tests/test_rank.py", None, '''

def test_percentile_interpolates():
    xs = [1, 2, 3, 4, 5]
    assert percentile(xs, 50) == 3 and percentile(xs, 0) == 1 and percentile(xs, 25) == 2
    assert percentile([10, 20], 50) == 15 and percentile([10, 20], 75) == 17.5
    with pytest.raises(ValueError):
        percentile([], 50)
    with pytest.raises(ValueError):
        percentile(xs, 101)
''')],
     bad=[(RANK, '''\
    low = int(pos)
    high = min(low + 1, len(xs) - 1)
    return xs[low] + (xs[high] - xs[low]) * (pos - low)
''', '''\
    low = int(pos)
    return xs[low] + (xs[low + 1] - xs[low]) * (pos - low)
''')],
     loc=(RANK, "    return xs[low] + (xs[low + 1] - xs[low]) * (pos - low)"),
     note="the upper neighbour is read without a bound: q=100 and a single value raise IndexError",
     hidden='''\
from seqkit.rank import percentile


def test_the_top_percentile_and_a_single_value():
    assert percentile([1, 2, 3, 4, 5], 100) == 5 and percentile([10, 20], 100) == 20
    assert percentile([7], 50) == 7 and percentile([7], 0) == 7
''')

pair("sq-flatten-iter", "wrong_edge_case",
     "dedupe: flatten() takes any iterable",
     "flatten() only opened lists and tuples, so a range, a set or a generator inside the input was kept as one "
     "item. It now opens every iterable. Strings and bytes are still items, not iterables of characters. Test "
     "added.",
     base_ok=True,
     clean=[imp(DEDUPE, "def unique", "from collections.abc import Iterable"), (DEDUPE, '''\
    """Lists and tuples inside `nested` are replaced by their items, `depth` levels deep. Everything else,
    strings included, is an item."""
    out = []
    for item in nested:
        if isinstance(item, (list, tuple)) and depth > 0:
''', '''\
    """Iterables inside `nested` (lists, tuples, sets, ranges, generators) are replaced by their items, `depth`
    levels deep. Strings and bytes are items, not iterables of characters."""
    out = []
    for item in nested:
        if isinstance(item, Iterable) and not isinstance(item, (str, bytes)) and depth > 0:
'''), ("tests/test_dedupe.py", None, '''

def test_flatten_takes_any_iterable():
    assert flatten([range(3), (n * n for n in (3, 4))]) == [0, 1, 2, 9, 16]
    assert flatten([{7}, [8]]) == [7, 8]
''')],
     bad=[(DEDUPE, "        if isinstance(item, Iterable) and not isinstance(item, (str, bytes)) and depth > 0:",
           "        if isinstance(item, Iterable) and depth > 0:")],
     loc=(DEDUPE, "        if isinstance(item, Iterable) and depth > 0:"),
     note="strings and bytes are iterables too: 'ab' is split into characters",
     hidden='''\
from seqkit.dedupe import flatten


def test_strings_and_bytes_stay_whole():
    assert flatten(["ab", ["cd", "ef"]]) == ["ab", "cd", "ef"]
    assert flatten([b"xy", [1]]) == [b"xy", 1]
''')

UNIQUE_OLD = '''\
    seen: list = []
    out = []
    for item in seq:
        k = key(item) if key else item
        if k not in seen:
            seen.append(k)
            out.append(item)
    return out
'''
pair("sq-unique-set", "wrong_edge_case",
     "dedupe: unique() in linear time",
     "unique() looked every item up in a list of the keys seen so far, which is quadratic: 50,000 rows took "
     "seconds. Seen keys are now kept in a set. Order and results are unchanged, also for items that cannot be "
     "hashed (rows that are lists or dicts).",
     change="performance", base_ok=True,
     clean=[(DEDUPE, UNIQUE_OLD, '''\
    seen: set = set()
    seen_unhashable: list = []  # keys a set cannot hold (lists, dicts): compared with ==, as before
    out = []
    for item in seq:
        k = key(item) if key else item
        try:
            new = k not in seen
            seen.add(k)
        except TypeError:
            new = k not in seen_unhashable
            if new:
                seen_unhashable.append(k)
        if new:
            out.append(item)
    return out
''')],
     faulty=[(DEDUPE, UNIQUE_OLD, '''\
    # membership in a set is O(1); the list made every lookup a scan
    seen: set = set()
    out = []
    for item in seq:
        k = key(item) if key else item
        if k not in seen:
            seen.add(k)
            out.append(item)
    return out
''')],
     loc=(DEDUPE, "        if k not in seen:\n            seen.add(k)"),
     note="a set needs hashable keys: lists and dicts, which worked before, now raise TypeError",
     hidden='''\
from seqkit.dedupe import unique


def test_items_that_cannot_be_hashed():
    assert unique([[1], [1], [2]]) == [[1], [2]]
    assert unique([{"a": 1}, {"a": 1}, {"b": 2}]) == [{"a": 1}, {"b": 2}]
    assert unique(["ab", "ba", "cd"], key=sorted) == ["ab", "cd"]
''')

# ---------------------------------------------------------------- unsafe_input
pair("sq-page-args", "unsafe_input",
     "paginate: page_args() reads page and size from a query string",
     "Every list endpoint parsed ?page=&size= by hand. page_args(query) returns (number, size) for page(): text "
     "that is not a whole number raises ValueError (the handler turns it into a 400), and numbers out of range "
     "are clamped, so the result always has number >= 1 and 1 <= size <= max_size and can be passed on without "
     "further checks. Tests added.",
     clean=[(PAGE, None, '''

def page_args(query: dict, default_size: int = 20, max_size: int = 100) -> tuple[int, int]:
    """(number, size) for page() from the 'page' and 'size' fields of a request's query string. Text that is not a
    whole number is a ValueError; numbers out of range are clamped, so the result always has number >= 1 and
    1 <= size <= max_size."""
    try:
        number, size = int(query.get("page", 1)), int(query.get("size", default_size))
    except (TypeError, ValueError):
        raise ValueError("page and size must be whole numbers") from None
    return max(1, number), max(1, min(size, max_size))
'''), ("tests/test_paginate.py", "from seqkit.paginate import page, page_count",
       "from seqkit.paginate import page, page_args, page_count"),
            ("tests/test_paginate.py", None, '''

def test_page_args_reads_and_clamps_the_query():
    assert page_args({"page": "3", "size": "50"}) == (3, 50)
    assert page_args({}) == (1, 20) and page_args({"size": "5000"}) == (1, 100)
    assert page_args({"page": "0"}) == (1, 20) and page_args({"page": "-2", "size": "10"}) == (1, 10)
    with pytest.raises(ValueError):
        page_args({"page": "two"})
''')],
     bad=[(PAGE, "    return max(1, number), max(1, min(size, max_size))", "    return max(1, number), min(size, max_size)")],
     loc=(PAGE, "    return max(1, number), min(size, max_size)"),
     note="size has an upper bound only: ?size=0 or a negative size goes through to page() and slicing",
     hidden='''\
from seqkit.paginate import page, page_args


def test_a_size_below_one_is_clamped():
    assert page_args({"size": "0"}) == (1, 1) and page_args({"size": "-5"}) == (1, 1)
    assert page(list(range(10)), *page_args({"size": "-3"}))["items"] == [0]
''')

pair("sq-expand-ranges", "unsafe_input",
     "intervals: expand_ranges() reads a selection such as '1-3,7'",
     "The export dialog lets a user type the rows to export. expand_ranges(text, limit=10_000) returns the "
     "numbers of a comma-separated list of N and N-M parts. A malformed part raises ValueError. A selection of "
     "more than `limit` numbers raises ValueError as well, and that is checked before any range is expanded, so "
     "'1-999999999999' is refused without building a list. Tests added.",
     clean=[imp(IV, "def merge", "import re"), (IV, None, '''

_RANGE = re.compile(r"(\\d+)(?:-(\\d+))?")


def expand_ranges(text: str, limit: int = 10_000) -> list[int]:
    """'1-3,7' -> [1, 2, 3, 7]: a selection of rows or pages typed by a user. A part that is not N or N-M (with
    N <= M) is a ValueError. So is a selection of more than `limit` numbers; that is checked before any range is
    expanded."""
    spans = []
    for part in text.split(","):
        m = _RANGE.fullmatch(part.strip())
        if not m or (m.group(2) and int(m.group(2)) < int(m.group(1))):
            raise ValueError(f"bad range: {part.strip()!r}")
        spans.append((int(m.group(1)), int(m.group(2) or m.group(1))))
    if sum(high - low + 1 for low, high in spans) > limit:
        raise ValueError(f"the selection has more than {limit} numbers")
    return [n for low, high in spans for n in range(low, high + 1)]
'''), ("tests/test_intervals.py", "from seqkit.intervals import merge, overlaps, total_length",
       "import pytest\n\nfrom seqkit.intervals import expand_ranges, merge, overlaps, total_length"),
            ("tests/test_intervals.py", None, '''

def test_expand_ranges_reads_a_selection():
    assert expand_ranges("1-3,7") == [1, 2, 3, 7] and expand_ranges(" 2 , 4-5 ") == [2, 4, 5]
    assert expand_ranges("9") == [9] and expand_ranges("3-3") == [3]


@pytest.mark.parametrize("text", ["", "a", "3-1", "1-", "1--2", "1,,2"])
def test_expand_ranges_rejects_other_text(text):
    with pytest.raises(ValueError):
        expand_ranges(text)


def test_expand_ranges_has_a_limit():
    with pytest.raises(ValueError):
        expand_ranges(",".join(str(n) for n in range(20)), limit=10)
    assert len(expand_ranges("1-10", limit=10)) == 10
''')],
     bad=[(IV, "    if sum(high - low + 1 for low, high in spans) > limit:", "    if len(spans) > limit:")],
     loc=(IV, "    if len(spans) > limit:"),
     note="the limit counts the comma-separated parts, not the numbers: one part '1-999999999' passes and is "
          "expanded in memory",
     hidden='''\
import pytest

from seqkit.intervals import expand_ranges


@pytest.mark.parametrize("text, limit", [("1-500", 100), ("5-20000", 10_000), ("1-6,10-15", 11)])
def test_the_limit_counts_numbers_not_parts(text, limit):
    with pytest.raises(ValueError):
        expand_ranges(text, limit=limit)
''')

# ---------------------------------------------------------------- missing_test
pair("sq-rolling-mean", "missing_test", rule="edge",
     title="rank: rolling_mean() in one pass",
     desc="Adds rolling_mean(values, n): the mean of every run of n consecutive values, computed with a running "
          "sum instead of summing each window. The result has len(values) - n + 1 numbers, so it is empty when n "
          "is larger than the list. n below 1 raises ValueError. Tests cover n = 1, n equal to the length, n "
          "larger than the list, the empty list and n = 0.",
     clean=[(RANK, None, '''

def rolling_mean(values: list, n: int) -> list[float]:
    """The mean of every run of n consecutive values: len(values) - n + 1 numbers, none when n is larger than the
    list. One pass with a running sum."""
    if n < 1:
        raise ValueError("n must be at least 1")
    if n > len(values):
        return []
    total = sum(values[:n])
    out = [total / n]
    for i in range(n, len(values)):
        total += values[i] - values[i - n]
        out.append(total / n)
    return out
'''), ("tests/test_rank.py", "from seqkit.rank import dense_rank, median, top_k",
       "from seqkit.rank import dense_rank, median, rolling_mean, top_k"),
            ("tests/test_rank.py", None, '''

def test_rolling_mean_of_consecutive_runs():
    assert rolling_mean([1, 2, 3, 4], 2) == [1.5, 2.5, 3.5]
    assert rolling_mean([1, 2, 3], 1) == [1, 2, 3] and rolling_mean([1, 2, 3], 3) == [2]
    assert rolling_mean([1, 2, 3], 4) == [] and rolling_mean([], 2) == []
    with pytest.raises(ValueError):
        rolling_mean([1], 0)
''')],
     bad=[(RANK, "    if n > len(values):\n        return []\n    total = sum(values[:n])", "    total = sum(values[:n])"),
          ("tests/test_rank.py", "    assert rolling_mean([1, 2, 3], 4) == [] and rolling_mean([], 2) == []\n", "")],
     loc=(RANK, "    out = [total / n]"),
     note="the description says n larger than the list and the empty list are tested; they are not, and both "
          "return one made-up mean (sum / n) instead of nothing",
     hidden='''\
from seqkit.rank import rolling_mean


def test_no_window_fits():
    assert rolling_mean([1, 2, 3], 4) == [] and rolling_mean([], 2) == []
''')

pair("sq-ring-extend", "missing_test", rule="absent",
     title="ring: RingBuffer.extend() appends many items",
     desc="Callers looped over append(). extend(items) takes any iterable and appends its items in order; as with "
          "append, only the last `size` items remain. Covered by a new test in tests/test_ring.py (two extends "
          "that wrap around, and an empty one).",
     clean=[(RING, '''\
    def items(self) -> list:
''', '''\
    def extend(self, items) -> None:
        """Append every item in order; only the last `size` of them can remain."""
        for item in items:
            self.append(item)

    def items(self) -> list:
'''), ("tests/test_ring.py", None, '''

def test_extend_appends_in_order():
    ring = RingBuffer(3)
    ring.extend([1, 2])
    ring.extend(range(3, 8))
    assert ring.items() == [5, 6, 7] and ring.full()
    ring.extend([])
    assert ring.items() == [5, 6, 7]
''')],
     drop=["tests/test_ring.py"],
     mutants=[(RING, "            self.append(item)", "            self._slots[0] = item")],
     loc=(RING, "            self.append(item)"),
     note="the description names a new test in tests/test_ring.py; the diff has none")

pair("sq-rank-ties", "missing_test", rule="edge",
     title="rank: competition_rank() for league tables",
     desc="dense_rank gives 1, 2, 2, 3. League tables use competition ranking: equal values share a rank and the "
          "ranks after them are skipped (1, 2, 2, 4). Adds competition_rank(values), rank 1 for the largest "
          "value. Tests cover distinct values, ties and the empty list.",
     clean=[(RANK, None, '''

def competition_rank(values: list) -> list[int]:
    """Rank 1 for the largest value; equal values share a rank and the ranks after them are skipped ("1224"), as
    in league tables."""
    order = sorted(values, reverse=True)
    return [order.index(v) + 1 for v in values]
'''), ("tests/test_rank.py", "from seqkit.rank import dense_rank, median, top_k",
       "from seqkit.rank import competition_rank, dense_rank, median, top_k"),
            ("tests/test_rank.py", None, '''

def test_competition_rank_skips_after_ties():
    assert competition_rank([10, 30, 20]) == [3, 1, 2]
    assert competition_rank([5, 9, 9, 1]) == [3, 1, 1, 4]
    assert competition_rank([]) == []
''')],
     bad=[(RANK, "    order = sorted(values, reverse=True)\n    return [order.index(v) + 1 for v in values]\n",
           "    order = sorted(set(values), reverse=True)\n    return [order.index(v) + 1 for v in values]\n"),
          ("tests/test_rank.py", "    assert competition_rank([5, 9, 9, 1]) == [3, 1, 1, 4]\n", "")],
     loc=(RANK, '    in league tables."""\n    order = sorted(set(values), reverse=True)'),
     note="the description says ties are tested; they are not, and the function gives dense ranks (1, 2, 2, 3) "
          "because it ranks the distinct values",
     hidden='''\
from seqkit.rank import competition_rank


def test_ranks_after_a_tie_are_skipped():
    assert competition_rank([5, 9, 9, 1]) == [3, 1, 1, 4]
    assert competition_rank([2, 2, 2]) == [1, 1, 1] and competition_rank([1, 3, 3, 3, 0]) == [4, 1, 1, 1, 5]
''')

# ---------------------------------------------------------------- hidden_behaviour_change
MEDIAN_OLD = '''\
    xs = sorted(values)
    if not xs:
        return None
    mid = len(xs) // 2
    if len(xs) % 2:
        return xs[mid]
    return (xs[mid - 1] + xs[mid]) / 2
'''
pair("sq-median-stats", "hidden_behaviour_change",
     "rank: median() uses the statistics module",
     "median() carried its own middle-value arithmetic. The standard library has the same function, so the body "
     "now calls statistics.median. Cleanup only, the results are identical.",
     change="refactor", base_ok=True,
     clean=[imp(RANK, "def top_k", "import statistics"), (RANK, MEDIAN_OLD, '''\
    xs = list(values)
    return statistics.median(xs) if xs else None
''')],
     faulty=[imp(RANK, "def top_k", "import statistics"), (RANK, MEDIAN_OLD, '''\
    return statistics.median(values)
''')],
     loc=(RANK, "    return statistics.median(values)"),
     note="no values gave None; statistics.median raises StatisticsError",
     hidden='''\
from seqkit.rank import median


def test_no_values_have_no_median():
    assert median([]) is None and median(iter(())) is None
''')

pair("sq-lru-ordered", "hidden_behaviour_change",
     "cache: LRUCache on OrderedDict",
     "LRUCache kept the recency order in a list beside the dict, and list.remove made get() and put() O(n) in "
     "the capacity. An OrderedDict keeps the order itself (move_to_end, popitem(last=False)). Internal change: "
     "reading or writing a key still makes it the most recently used one, and the public interface is the same.",
     change="performance", base_ok=True,
     clean=[imp(CACHE, "class LRUCache", "from collections import OrderedDict"), (CACHE, '''\
        self._data: dict = {}
        self._order: list = []  # keys, least recently used first
''', '''\
        self._data: OrderedDict = OrderedDict()  # least recently used first
'''), (CACHE, '''\
        self._order.remove(key)
        self._order.append(key)
        return self._data[key]
''', '''\
        self._data.move_to_end(key)
        return self._data[key]
'''), (CACHE, '''\
        if key in self._data:
            self._order.remove(key)
        elif len(self._data) >= self.capacity:
            oldest = self._order.pop(0)
            del self._data[oldest]
        self._data[key] = value
        self._order.append(key)
''', '''\
        if key in self._data:
            self._data.move_to_end(key)
        elif len(self._data) >= self.capacity:
            self._data.popitem(last=False)
        self._data[key] = value
''')],
     bad=[(CACHE, '''\
        if key in self._data:
            self._data.move_to_end(key)
        elif len(self._data) >= self.capacity:
            self._data.popitem(last=False)
''', '''\
        if key not in self._data and len(self._data) >= self.capacity:
            self._data.popitem(last=False)
''')],
     loc=(CACHE, "        if key not in self._data and len(self._data) >= self.capacity:"),
     note="writing an existing key no longer moves it to the most recent end (an OrderedDict keeps the old "
          "position on assignment), so a key that was just updated can be the next one dropped",
     hidden='''\
from seqkit.cache import LRUCache


def test_writing_an_existing_key_makes_it_the_most_recent():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("a", 10)
    cache.put("c", 3)
    assert "a" in cache and "b" not in cache and cache.get("a") == 10
''')

MERGE_OLD = '''\
    out: list[tuple] = []
    for low, high in sorted(intervals):
'''
pair("sq-merge-sorted", "hidden_behaviour_change",
     "intervals.merge: skip the sort for sorted input",
     "Intervals mostly arrive in order (they come from an index scan) and merge() sorted them again on every "
     "call. It now checks the order in one pass and sorts only when that is needed. The result is the same and "
     "the argument is still not modified.",
     change="performance", base_ok=True,
     clean=[(IV, MERGE_OLD, '''\
    intervals = list(intervals)
    if any(a > b for a, b in zip(intervals, intervals[1:])):  # sort only when the input is out of order
        intervals = sorted(intervals)
    out: list[tuple] = []
    for low, high in intervals:
''')],
     faulty=[(IV, MERGE_OLD, '''\
    # sorted input (the common case) costs one pass of comparisons and no copy
    if any(a > b for a, b in zip(intervals, intervals[1:])):  # sort only when the input is out of order
        intervals.sort()
    out: list[tuple] = []
    for low, high in intervals:
''')],
     loc=(IV, "        intervals.sort()"),
     note="sorts the caller's list in place (the argument is modified) and no longer accepts a tuple or an iterator",
     hidden='''\
from seqkit.intervals import merge


def test_merge_leaves_its_argument_alone():
    given = [(8, 9), (1, 2), (5, 6)]
    assert merge(given) == [(1, 2), (5, 6), (8, 9)] and given == [(8, 9), (1, 2), (5, 6)]


def test_merge_takes_any_iterable():
    assert merge(((5, 7), (1, 6))) == [(1, 7)]
    assert merge(iter([(3, 4), (1, 2)])) == [(1, 2), (3, 4)]
''')

FIND_OLD = '''\
    lo, hi = 0, len(xs)
    while lo < hi:
        mid = (lo + hi) // 2
        if xs[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    if lo < len(xs) and xs[lo] == x:
        return lo
    return -1
'''
pair("sq-find-bisect", "hidden_behaviour_change",
     "search: find_first on the bisect module",
     "find_first had a hand-written binary search. The standard bisect module does the same search in C; the "
     "function now calls it and keeps the -1 for a missing item. No behaviour change.",
     change="refactor", base_ok=True,
     clean=[imp(SEARCH, "def find_first", "import bisect"), (SEARCH, FIND_OLD, '''\
    i = bisect.bisect_left(xs, x)
    return i if i < len(xs) and xs[i] == x else -1
''')],
     faulty=[imp(SEARCH, "def find_first", "import bisect"), (SEARCH, FIND_OLD, '''\
    i = bisect.bisect_right(xs, x) - 1
    return i if i >= 0 and xs[i] == x else -1
''')],
     loc=(SEARCH, "    i = bisect.bisect_right(xs, x) - 1"),
     note="bisect_right - 1 is the last equal item, not the first: with repeats the index changes",
     hidden='''\
from seqkit.search import find_first


def test_the_first_of_several_equal_items():
    assert find_first([1, 2, 2, 2, 3], 2) == 1 and find_first([5, 5], 5) == 0
    assert find_first([1, 1, 4, 4, 4], 4) == 2
''')
