"""Pair specs on the textkit snapshot (plain-text helpers). Format: see build.py and spec_judgetools.py."""

REPO = "textkit"
PAIRS = []
WRAP, SLUG, DUR, NUM, TABLE, TPL, CSV = (f"textkit/{m}.py" for m in
                                         ("wrap", "slug", "duration", "numfmt", "table", "template", "csvlite"))


def pair(key, kind, title, desc, clean, loc, hidden=None, **kw):
    PAIRS.append(dict(key=key, repo=REPO, kind=kind, title=title, desc=desc, clean=clean, loc=loc, hidden=hidden, **kw))


# ---------------------------------------------------------------- off_by_one
pair("tk-truncate-words", "off_by_one",
     "wrap: truncate(whole_words=True) cuts between words",
     "A truncated title such as \"the quick b...\" reads badly. With `whole_words=True` the cut moves back to the "
     "end of the last word that fits completely in `width - len(ellipsis)` characters; when there is no earlier "
     "space the text is cut as before. The default is unchanged. Test added.",
     clean=[(WRAP, '''\
def truncate(text: str, width: int, ellipsis: str = "...") -> str:
    """The text cut to at most `width` characters; a cut text ends with the ellipsis."""
''', '''\
def truncate(text: str, width: int, ellipsis: str = "...", whole_words: bool = False) -> str:
    """The text cut to at most `width` characters; a cut text ends with the ellipsis. With whole_words the cut
    moves back to the end of the last word that fits completely, so no word is cut in half."""
'''), (WRAP, '''\
    cut = width - len(ellipsis)
    return text[:cut] + ellipsis
''', '''\
    cut = width - len(ellipsis)
    if whole_words:
        space = text.rfind(" ", 0, cut + 1)  # a space at index `cut`: a word ends exactly where the room ends
        if space > 0:
            cut = space
    return text[:cut] + ellipsis
'''), ("tests/test_wrap.py", None, '''

def test_truncate_whole_words_does_not_cut_a_word():
    assert truncate("the quick brown fox", 14, whole_words=True) == "the quick..."
    assert truncate("the quick brown fox", 14) == "the quick b..."
    assert truncate("extraordinarily long", 10, whole_words=True) == "extraor..."  # no earlier space: plain cut
    assert truncate("short", 10, whole_words=True) == "short"
''')],
     bad=[(WRAP, '''        space = text.rfind(" ", 0, cut + 1)  # a space at index `cut`: a word ends exactly where the room ends
''', '''        space = text.rfind(" ", 0, cut)
''')],
     loc=(WRAP, '        space = text.rfind(" ", 0, cut)\n'),
     note="the search for the last space stops one character early: a word that ends exactly at the cut is dropped",
     hidden='''\
from textkit.wrap import truncate


def test_a_word_that_ends_exactly_at_the_cut_is_kept():
    assert truncate("the quick brown fox", 12, whole_words=True) == "the quick..."
    assert truncate("hello world foo", 14, whole_words=True) == "hello world..."
    assert truncate("hello world foo", 13, whole_words=True) == "hello..."
''')

pair("tk-wrap-exact", "off_by_one",
     "wrap: keep a running line length",
     "wrap() joined the current line plus the next word for every word only to measure it, which is quadratic in "
     "the number of words per line. It now keeps the length of the current line as a running total. No change in "
     "output; the existing tests cover it.",
     change="performance", base_ok=True,
     clean=[(WRAP, '''\
    current: list[str] = []
    for word in text.split():
        if current and len(" ".join(current + [word])) > width:
            lines.append(" ".join(current))
            current = []
        current.append(word)
''', '''\
    current: list[str] = []
    length = 0  # length of the current line once joined
    for word in text.split():
        if current and length + 1 + len(word) > width:
            lines.append(" ".join(current))
            current, length = [], 0
        length += len(word) + (1 if current else 0)
        current.append(word)
''')],
     bad=[(WRAP, "length + 1 + len(word) > width", "length + 1 + len(word) >= width")],
     loc=(WRAP, "        if current and length + 1 + len(word) >= width:"),
     note=">= instead of >: a word that would fill the line exactly is moved to the next line",
     hidden='''\
from textkit.wrap import wrap


def test_a_word_that_fits_exactly_stays_on_the_line():
    assert wrap("aaa bbb cc", 7) == ["aaa bbb", "cc"]
    assert wrap("ab cd", 5) == ["ab cd"]
    assert wrap("the quick brown fox", 9) == ["the quick", "brown fox"]
''')

pair("tk-format-units", "off_by_one",
     "duration: format_duration walks the unit table",
     "format_duration had one branch for d/h/m and a special case for seconds. It now walks UNITS (largest first) "
     "and takes each count with divmod, so a new unit only needs a table entry. Behaviour is the same: zero "
     "counts are left out and 0 prints as '0s'.",
     change="refactor", base_ok=True,
     clean=[(DUR, '''\
    out = ""
    for unit in "dhm":
        if seconds >= UNITS[unit]:
            out += f"{seconds // UNITS[unit]}{unit}"
            seconds %= UNITS[unit]
    if seconds or not out:
        out += f"{seconds}s"
    return out
''', '''\
    parts = []
    for unit, size in UNITS.items():  # largest unit first
        count, seconds = divmod(seconds, size)
        if count:
            parts.append(f"{count}{unit}")
    return "".join(parts) or "0s"
''')],
     bad=[(DUR, '''\
        count, seconds = divmod(seconds, size)
        if count:
            parts.append(f"{count}{unit}")
''', '''\
        if seconds > size:
            count, seconds = divmod(seconds, size)
            parts.append(f"{count}{unit}")
''')],
     loc=(DUR, "        if seconds > size:"),
     note="> instead of >=: exactly one unit (60 s, 3600 s, a single remaining second) is not converted",
     hidden='''\
from textkit.duration import format_duration


def test_whole_units_and_single_seconds():
    assert format_duration(60) == "1m" and format_duration(3600) == "1h" and format_duration(86400) == "1d"
    assert format_duration(61) == "1m1s" and format_duration(1) == "1s"
''')

pair("tk-group-digits", "off_by_one",
     "numfmt: group_digits by slicing",
     "group_digits built the groups with list.insert(0, ...) in a loop that re-sliced the string each time. It now "
     "computes the length of the leading group and slices the rest in steps of three. Same output for every "
     "input.",
     change="refactor", base_ok=True,
     clean=[(NUM, '''\
    groups: list[str] = []
    while digits:
        groups.insert(0, digits[-3:])
        digits = digits[:-3]
    return sign + sep.join(groups)
''', '''\
    head = len(digits) % 3  # the leading group is shorter when the length is not a multiple of three
    groups = [digits[i:i + 3] for i in range(head, len(digits), 3)]
    if head:
        groups.insert(0, digits[:head])
    return sign + sep.join(groups)
''')],
     bad=[(NUM, '''\
    groups = [digits[i:i + 3] for i in range(head, len(digits), 3)]
    if head:
        groups.insert(0, digits[:head])
''', '''\
    groups = [digits[:head]] + [digits[i:i + 3] for i in range(head, len(digits), 3)]
''')],
     loc=(NUM, "    groups = [digits[:head]] + "),
     note="an empty leading group when the digit count is a multiple of three: 123456 -> ',123,456'",
     hidden='''\
from textkit.numfmt import group_digits


def test_digit_counts_that_are_a_multiple_of_three():
    assert group_digits(123) == "123" and group_digits(123456) == "123,456"
    assert group_digits(-100000) == "-100,000" and group_digits(999999999, sep=".") == "999.999.999"
''')

# ---------------------------------------------------------------- wrong_edge_case
pair("tk-title-small", "wrong_edge_case",
     "slug: title_case(small_words=True) keeps articles and short prepositions lower-case",
     "Headline style: with `small_words=True` the words a, an, and, in, of, on, or, the, to stay lower-case, "
     "except when one of them opens the title (\"The Lord of the Rings\"). Default behaviour is unchanged. Test "
     "added.",
     clean=[(SLUG, '''\
def title_case(text: str) -> str:
    """Capitalise the first letter of every word; the other letters stay as they are."""
    return " ".join(word[:1].upper() + word[1:] for word in text.split())
''', '''\
SMALL_WORDS = frozenset({"a", "an", "and", "in", "of", "on", "or", "the", "to"})


def title_case(text: str, small_words: bool = False) -> str:
    """Capitalise the first letter of every word; the other letters stay as they are. With small_words, articles,
    conjunctions and short prepositions stay lower-case unless they open the title."""
    out = []
    for i, word in enumerate(text.split()):
        if small_words and i > 0 and word.lower() in SMALL_WORDS:
            out.append(word.lower())
        else:
            out.append(word[:1].upper() + word[1:])
    return " ".join(out)
'''), ("tests/test_slug.py", None, '''

def test_title_case_can_keep_small_words_lower():
    assert title_case("war and peace", small_words=True) == "War and Peace"
    assert title_case("lord OF the rings", small_words=True) == "Lord of the Rings"
    assert title_case("war and peace") == "War And Peace"
''')],
     bad=[(SLUG, '''\
    for i, word in enumerate(text.split()):
        if small_words and i > 0 and word.lower() in SMALL_WORDS:
''', '''\
    for word in text.split():
        if small_words and word.lower() in SMALL_WORDS:
''')],
     loc=(SLUG, "        if small_words and word.lower() in SMALL_WORDS:"),
     note="a small word that opens the title is lower-cased too",
     hidden='''\
from textkit.slug import title_case


def test_a_small_word_that_opens_the_title_is_capitalised():
    assert title_case("the lord of the rings", small_words=True) == "The Lord of the Rings"
    assert title_case("a tale of two cities", small_words=True) == "A Tale of Two Cities"
''')

pair("tk-duration-spaces", "wrong_edge_case",
     "duration: parse_duration accepts upper-case units and spaces",
     "People type '1H 30M'. The parser now lower-cases the text and allows spaces between the parts (and around "
     "the whole text); the matching is done with findall and a check that nothing but spaces is left over. "
     "Everything that was rejected before for other reasons is still rejected: unknown units, a unit twice, "
     "smaller unit first, text without any part. Tests added.",
     base_ok=True,
     clean=[(DUR, '''\
    """'1h30m' -> 5400. Units d, h, m, s; each at most once and the larger unit first. Anything else is a
    ValueError."""
    pos, total, seen = 0, 0, []
    while pos < len(text):
        m = _PART.match(text, pos)
        if not m:
            raise ValueError(f"bad duration: {text!r}")
        total += int(m.group(1)) * UNITS[m.group(2)]
        seen.append(m.group(2))
        pos = m.end()
    if not seen or seen != sorted(set(seen), key="dhms".index):
        raise ValueError(f"bad duration: {text!r}")
    return total
''', '''\
    """'1h30m' -> 5400. Units d, h, m, s; each at most once and the larger unit first. Upper-case units and spaces
    between the parts are accepted ('1H 30M'). Anything else is a ValueError."""
    lowered = text.lower()
    parts = _PART.findall(lowered)
    seen = [unit for _, unit in parts]
    leftover = _PART.sub("", lowered).strip()  # only spaces may stand between the parts
    if not parts or leftover or seen != sorted(set(seen), key="dhms".index):
        raise ValueError(f"bad duration: {text!r}")
    return sum(int(count) * UNITS[unit] for count, unit in parts)
'''), ("tests/test_duration.py", None, '''

def test_parse_duration_accepts_upper_case_and_spaces():
    assert parse_duration("1H30M") == 5400
    assert parse_duration("1h 30m") == 5400 and parse_duration(" 2d  4h ") == 2 * 86400 + 4 * 3600
    with pytest.raises(ValueError):
        parse_duration("1h + 30m")
''')],
     bad=[(DUR, "    if not parts or leftover or seen != ", "    if leftover or seen != ")],
     loc=(DUR, "    if leftover or seen != "),
     note="text without any part (empty, or only spaces) is no longer rejected: it parses as 0 seconds",
     hidden='''\
import pytest

from textkit.duration import parse_duration


@pytest.mark.parametrize("text", ["", "   "])
def test_text_without_any_part_is_rejected(text):
    with pytest.raises(ValueError):
        parse_duration(text)
''')

SPLIT_HEAD = ('''\
def split_line(line: str, sep: str = ",") -> list[str]:
    """Split one line. A field in double quotes may hold the separator; two quotes inside it stand for one."""
''', '''\
def split_line(line: str, sep: str = ",", strip: bool = False) -> list[str]:
    """Split one line. A field in double quotes may hold the separator; two quotes inside it stand for one.
    With strip, spaces around an unquoted field are dropped; a quoted field keeps its spaces."""
''')
SPLIT_TEST = ("tests/test_csvlite.py", None, '''

def test_split_line_can_strip_unquoted_fields():
    assert split_line("a , b,c ", strip=True) == ["a", "b", "c"]
    assert split_line(" a ,b") == [" a ", "b"]
    assert split_line(' x ,"y,z"', strip=True) == ["x", "y,z"]
''')
pair("tk-csv-strip", "wrong_edge_case",
     "csvlite: split_line(strip=True) drops spaces around unquoted fields",
     "Hand-edited CSV often has 'a , b'. With `strip=True` the spaces around an unquoted field are dropped. A "
     "quoted field keeps its spaces: quoting is how join_line protects a value that starts or ends with a space, "
     "so a round trip stays exact. Default unchanged. Test added.",
     clean=[(CSV,) + SPLIT_HEAD, (CSV, '''\
    quoted, i = False, 0
''', '''\
    quoted, was_quoted, i = False, False, 0

    def close() -> None:
        text = "".join(cur)
        fields.append(text.strip() if strip and not was_quoted else text)

'''), (CSV, '''\
        elif ch == '"':
            quoted = True
        elif ch == sep:
            fields.append("".join(cur))
            cur = []
''', '''\
        elif ch == '"':
            quoted = was_quoted = True
        elif ch == sep:
            close()
            cur, was_quoted = [], False
'''), (CSV, '''\
        i += 1
    fields.append("".join(cur))
    return fields
''', '''\
        i += 1
    close()
    return fields
'''), SPLIT_TEST],
     faulty=[(CSV,) + SPLIT_HEAD, (CSV, '''\
    fields.append("".join(cur))
    return fields
''', '''\
    fields.append("".join(cur))
    if strip:
        fields = [field.strip() for field in fields]
    return fields
'''), SPLIT_TEST],
     loc=(CSV, "        fields = [field.strip() for field in fields]"),
     note="strips every field, also the quoted ones whose spaces are data",
     hidden='''\
from textkit.csvlite import join_line, split_line


def test_a_quoted_field_keeps_its_spaces():
    assert split_line('a," b "', strip=True) == ["a", " b "]
    assert split_line(join_line(["k", " padded "]), strip=True) == ["k", " padded "]
''')

# ---------------------------------------------------------------- unsafe_input
LOOKUP_OPS = [(TPL, r'_FIELD = re.compile(r"\{\{\s*(\w+)\s*\}\}")', r'_FIELD = re.compile(r"\{\{\s*(\w+(?:\.\w+)*)\s*\}\}")'),
              (TPL, '''\
    """Replace every {{name}} with str(values[name]). A name that is not in values raises KeyError. The values are
''', '''\
    """Replace every {{name}} with str(values[name]). A name that is not in values raises KeyError. A dotted name
    walks nested dictionaries: {{user.name}} is values['user']['name']. The values are
'''), (TPL, "        value = str(values[m.group(1)])", "        value = str(lookup(values, m.group(1)))"),
              ("tests/test_template.py", None, '''

def test_dotted_names_walk_nested_dictionaries():
    values = {"user": {"name": "Ann", "address": {"city": "<Oslo>"}}}
    assert render("{{user.name}} / {{ user.address.city }}", values) == "Ann / &lt;Oslo&gt;"
    with pytest.raises(KeyError):
        render("{{user.age}}", values)
''')]
pair("tk-template-dotted", "unsafe_input",
     "template: dotted names for nested values",
     "Templates are edited by people who are not developers, and the values handed to render() come from request "
     "handlers. `{{user.name}}` now reads values['user']['name']; any depth works. Only dictionaries are walked, "
     "and a missing key raises KeyError as before. Escaping is unchanged. Test added.",
     clean=LOOKUP_OPS + [(TPL, '''\
def render(template: str, values: dict, escape: bool = True) -> str:
''', '''\
def lookup(values: dict, path: str):
    """values['a']['b'] for the path 'a.b'. Only dictionaries are walked; anything else on the way is a KeyError."""
    current = values
    for part in path.split("."):
        if not isinstance(current, dict):
            raise KeyError(path)
        current = current[part]
    return current


def render(template: str, values: dict, escape: bool = True) -> str:
''')],
     faulty=LOOKUP_OPS + [(TPL, '''\
def render(template: str, values: dict, escape: bool = True) -> str:
''', '''\
def lookup(values: dict, path: str):
    """values['a']['b'] for the path 'a.b'; a part that is not there is a KeyError."""
    current = values
    for part in path.split("."):
        try:
            current = current[part] if isinstance(current, dict) else getattr(current, part)
        except AttributeError:
            raise KeyError(path) from None
    return current


def render(template: str, values: dict, escape: bool = True) -> str:
''')],
     loc=(TPL, "            current = current[part] if isinstance(current, dict) else getattr(current, part)"),
     note="getattr on non-dict values: a template can read any attribute of an object in values "
          "(password fields, __class__, __dict__)",
     hidden='''\
import pytest

from textkit.template import render


class Account:
    def __init__(self):
        self.name = "ann"
        self.password_hash = "s3cr3t-hash"


@pytest.mark.parametrize("field", ["account.password_hash", "account.__class__", "account.__dict__", "n.real",
                                   "n.__class__"])
def test_a_template_cannot_reach_object_attributes(field):
    with pytest.raises(KeyError):
        render("{{" + field + "}}", {"account": Account(), "n": 3})
''')

BYTES_DOC = '''\
    """'1.5 KiB' -> 1536: the reverse of format_bytes, for sizes typed by a user (upload limits, quotas). Only a
    plain non-negative decimal number followed by a unit is accepted; anything else is a ValueError."""
'''
BYTES_TESTS = [("tests/test_numfmt.py", "from textkit.numfmt import format_bytes, group_digits",
                "from textkit.numfmt import format_bytes, group_digits, parse_bytes"),
               ("tests/test_numfmt.py", None, '''

def test_parse_bytes_reads_what_format_bytes_writes():
    assert parse_bytes("1.5 KiB") == 1536 and parse_bytes("512 B") == 512
    assert parse_bytes("2GiB") == 2 * 1024 ** 3 and parse_bytes(" 10 mib ") == 10 * 1024 ** 2
    for n in (0, 1023, 4096, 7 * 1024 ** 2):
        assert parse_bytes(format_bytes(n)) == n


@pytest.mark.parametrize("text", ["", "12", "KiB", "ten MiB", "5 TB"])
def test_parse_bytes_rejects_other_text(text):
    with pytest.raises(ValueError):
        parse_bytes(text)
''')]
pair("tk-parse-bytes", "unsafe_input",
     "numfmt: parse_bytes reads '1.5 KiB' back into a byte count",
     "The upload limit and the quota fields are typed by users as '10 MiB'. parse_bytes is the reverse of "
     "format_bytes: a plain non-negative decimal number, optional space, then B, KiB, MiB or GiB in any letter "
     "case. Everything else raises ValueError, so the caller has one error to handle. Tests added: round trip "
     "with format_bytes and rejected text.",
     clean=[(NUM, "from __future__ import annotations\n\nBYTE_UNITS", "from __future__ import annotations\n\nimport re\n\nBYTE_UNITS"),
            (NUM, None, '''

_SIZE = re.compile(r"(\\d+(?:\\.\\d+)?)\\s*(B|KiB|MiB|GiB)", re.IGNORECASE)
_FACTOR = {unit.lower(): 1024 ** i for i, unit in enumerate(BYTE_UNITS)}


def parse_bytes(text: str) -> int:
''' + BYTES_DOC + '''\
    m = _SIZE.fullmatch(text.strip())
    if not m:
        raise ValueError(f"bad size: {text!r}")
    return int(float(m.group(1)) * _FACTOR[m.group(2).lower()])
''')] + BYTES_TESTS,
     faulty=[(NUM, None, '''

_FACTOR = {unit.lower(): 1024 ** i for i, unit in enumerate(BYTE_UNITS)}


def parse_bytes(text: str) -> int:
''' + BYTES_DOC + '''\
    lowered = text.strip().lower()
    for unit in sorted(_FACTOR, key=len, reverse=True):  # 'kib' before 'b'
        if lowered.endswith(unit):
            try:
                return int(float(lowered[:-len(unit)]) * _FACTOR[unit])
            except ValueError:
                break
    raise ValueError(f"bad size: {text!r}")
''')] + BYTES_TESTS,
     loc=(NUM, "                return int(float(lowered[:-len(unit)]) * _FACTOR[unit])"),
     note="float() on the user's text: negative sizes, exponents and underscores are accepted, 'inf' raises "
          "OverflowError instead of ValueError",
     hidden='''\
import pytest

from textkit.numfmt import parse_bytes


@pytest.mark.parametrize("text", ["-1 KiB", "-0.5MiB", "inf GiB", "1e3 KiB", "nan B", "+5 B", "1_000 B"])
def test_parse_bytes_takes_plain_non_negative_numbers_only(text):
    with pytest.raises(ValueError):
        parse_bytes(text)
''')

pair("tk-hard-wrap", "unsafe_input",
     "wrap: hard_wrap cuts text into fixed-width pieces",
     "For ids, hashes and base64 there are no words to wrap at. hard_wrap(text, width) cuts the text into pieces "
     "of exactly `width` characters (the last may be shorter). The width comes from a caller's setting, so, like "
     "wrap(), a width below 1 raises ValueError instead of returning something odd. Test added.",
     clean=[(WRAP, None, '''

def hard_wrap(text: str, width: int) -> list[str]:
    """Cut the text into pieces of exactly `width` characters (the last one may be shorter), ignoring words: for
    ids, hashes and encoded data. Like wrap(), a width below 1 is a ValueError."""
    if width < 1:
        raise ValueError("width must be at least 1")
    return [text[i:i + width] for i in range(0, len(text), width)]
'''), ("tests/test_wrap.py", "from textkit.wrap import indent, truncate, wrap",
       "from textkit.wrap import hard_wrap, indent, truncate, wrap"),
            ("tests/test_wrap.py", None, '''

def test_hard_wrap_cuts_fixed_pieces():
    assert hard_wrap("abcdefgh", 3) == ["abc", "def", "gh"]
    assert hard_wrap("abcdef", 3) == ["abc", "def"] and hard_wrap("", 4) == []
    with pytest.raises(ValueError):
        hard_wrap("abc", 0)
''')],
     bad=[(WRAP, '''\
    ids, hashes and encoded data. Like wrap(), a width below 1 is a ValueError."""
    if width < 1:
        raise ValueError("width must be at least 1")
''', '''\
    ids, hashes and encoded data. Like wrap(), a width below 1 is a ValueError."""
''')],
     loc=(WRAP, "    return [text[i:i + width] for i in range(0, len(text), width)]"),
     note="no width check: 0 raises only by accident (range step), a negative width silently returns no pieces",
     hidden='''\
import pytest

from textkit.wrap import hard_wrap


@pytest.mark.parametrize("width", [-1, -8])
def test_a_negative_width_is_refused(width):
    with pytest.raises(ValueError):
        hard_wrap("abcdef", width)
''')

# ---------------------------------------------------------------- missing_test
pair("tk-ordinal", "missing_test", rule="edge",
     title="numfmt: ordinal() for '1st', '2nd', '3rd', '4th'",
     desc="Adds ordinal(n) for rank columns. The suffix follows the last digit, except that numbers ending in 11, "
          "12 or 13 take 'th' (11th, 112th). Negative numbers raise ValueError. Tests cover each suffix, the "
          "teens including 111-113, zero and a negative number.",
     clean=[(NUM, None, '''

def ordinal(n: int) -> str:
    """1 -> '1st', 2 -> '2nd', 3 -> '3rd', 4 -> '4th'; numbers ending in 11, 12 or 13 take 'th'."""
    if n < 0:
        raise ValueError("no ordinal of a negative number")
    if n % 100 in (11, 12, 13):
        return f"{n}th"
    return f"{n}" + {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
'''), ("tests/test_numfmt.py", "from textkit.numfmt import format_bytes, group_digits",
       "from textkit.numfmt import format_bytes, group_digits, ordinal"),
            ("tests/test_numfmt.py", None, '''

def test_ordinal_suffixes():
    assert [ordinal(n) for n in (1, 2, 3, 4, 10)] == ["1st", "2nd", "3rd", "4th", "10th"]
    assert [ordinal(n) for n in (11, 12, 13)] == ["11th", "12th", "13th"]
    assert [ordinal(n) for n in (21, 22, 23, 101)] == ["21st", "22nd", "23rd", "101st"]
    assert [ordinal(n) for n in (111, 112, 113, 1011)] == ["111th", "112th", "113th", "1011th"]
    assert ordinal(0) == "0th"
    with pytest.raises(ValueError):
        ordinal(-1)
''')],
     bad=[(NUM, "    if n % 100 in (11, 12, 13):", "    if n in (11, 12, 13):"),
          ("tests/test_numfmt.py",
           '    assert [ordinal(n) for n in (111, 112, 113, 1011)] == ["111th", "112th", "113th", "1011th"]\n', "")],
     loc=(NUM, "    if n in (11, 12, 13):"),
     note="the description says 111-113 are tested; the test is not in the diff and 111 gives '111st'",
     hidden='''\
from textkit.numfmt import ordinal


def test_numbers_ending_in_11_12_13_take_th():
    assert [ordinal(n) for n in (111, 112, 113, 1011, 212)] == ["111th", "112th", "113th", "1011th", "212th"]
''')

pair("tk-percent", "missing_test", rule="absent",
     title="numfmt: percent() prints a share of 1",
     desc="Adds percent(share, digits=1): 0.256 -> '25.6%'. The share is a fraction of 1 (never already a "
          "percentage) and None, meaning no data, prints as '-'. Unit tests for the rounding, the digits argument "
          "and the None case are in tests/test_numfmt.py.",
     clean=[(NUM, None, '''

def percent(share: float | None, digits: int = 1) -> str:
    """0.256 -> '25.6%'. The share is a fraction of 1; None (no data) prints as '-'."""
    if share is None:
        return "-"
    return f"{share * 100:.{digits}f}%"
'''), ("tests/test_numfmt.py", "from textkit.numfmt import format_bytes, group_digits",
       "from textkit.numfmt import format_bytes, group_digits, percent"),
            ("tests/test_numfmt.py", None, '''

def test_percent_prints_a_share_of_one():
    assert percent(0.256) == "25.6%" and percent(1) == "100.0%" and percent(0) == "0.0%"
    assert percent(0.12346, digits=2) == "12.35%" and percent(0.5, digits=0) == "50%"
    assert percent(None) == "-"
''')],
     drop=["tests/test_numfmt.py"],
     mutants=[(NUM, "share * 100", "share * 10"), (NUM, '        return "-"', '        return "0%"')],
     loc=(NUM, '    return f"{share * 100:.{digits}f}%"'),
     note="the description names unit tests in tests/test_numfmt.py; the diff has none")

pair("tk-table-align", "missing_test", rule="edge",
     title="table: align argument for right-aligned columns",
     desc="Numbers read better right-aligned. render() takes `align`, one letter per column ('l' or 'r', for "
          "example \"lrr\"); columns the string does not reach stay left-aligned, so \"lr\" on a three-column table "
          "is fine. Any other letter raises ValueError. Tests: right-aligned numbers, an invalid letter, and an "
          "align string shorter than the table.",
     clean=[(TABLE, '''\
def render(rows: list[list], headers: list[str]) -> str:
    """Columns padded to their widest cell, ' | ' between columns, a rule under the header, no trailing spaces.
    Every row must have one cell per header."""
''', '''\
def render(rows: list[list], headers: list[str], align: str = "") -> str:
    """Columns padded to their widest cell, ' | ' between columns, a rule under the header, no trailing spaces.
    Every row must have one cell per header. align has one letter per column, 'l' or 'r' ("lrr"); columns it does
    not reach are left-aligned."""
    if set(align) - {"l", "r"}:
        raise ValueError(f"align takes 'l' and 'r' only: {align!r}")
'''), (TABLE, '''\
    lines = [" | ".join(c.ljust(w) for c, w in zip(row, widths)).rstrip() for row in cells]
''', '''\
    pads = [str.rjust if a == "r" else str.ljust for a in align.ljust(len(headers), "l")]
    lines = [" | ".join(pad(c, w) for pad, c, w in zip(pads, row, widths)).rstrip() for row in cells]
'''), ("tests/test_table.py", None, '''

def test_render_right_aligns_columns():
    text = render([["apple", 3], ["fig", 12]], ["name", "count"], align="lr")
    assert text.splitlines() == ["name  | count", "------+------", "apple |     3", "fig   |    12"]
    with pytest.raises(ValueError):
        render([], ["a"], align="x")


def test_render_left_aligns_columns_the_align_string_does_not_reach():
    text = render([["a", 1, "x"], ["bb", 22, "yy"]], ["k", "n", "note"], align="lr")
    assert text.splitlines() == ["k  |  n | note", "---+----+-----", "a  |  1 | x", "bb | 22 | yy"]
''')],
     bad=[(TABLE, 'for a in align.ljust(len(headers), "l")]', 'for a in align or "l" * len(headers)]'),
          ("tests/test_table.py", '''

def test_render_left_aligns_columns_the_align_string_does_not_reach():
    text = render([["a", 1, "x"], ["bb", 22, "yy"]], ["k", "n", "note"], align="lr")
    assert text.splitlines() == ["k  |  n | note", "---+----+-----", "a  |  1 | x", "bb | 22 | yy"]
''', "")],
     loc=(TABLE, '    pads = [str.rjust if a == "r" else str.ljust for a in align or "l" * len(headers)]'),
     note="the description says a short align string is tested; it is not, and the columns beyond it are dropped "
          "from every line (zip stops at the shortest)",
     hidden='''\
from textkit.table import render


def test_columns_beyond_the_align_string_are_left_aligned():
    text = render([["a", 1, "x"], ["bb", 22, "yy"]], ["k", "n", "note"], align="lr")
    assert text.splitlines() == ["k  |  n | note", "---+----+-----", "a  |  1 | x", "bb | 22 | yy"]
''')

# ---------------------------------------------------------------- hidden_behaviour_change
pair("tk-slug-regex", "hidden_behaviour_change",
     "slug: compile the regular expressions once",
     "slugify and snake_case compiled their patterns on every call (re caches them, but the lookup shows up when "
     "slugging a whole catalogue). The patterns are now module constants shared by both functions. Pure "
     "refactor: no change in output.",
     change="performance", base_ok=True,
     clean=[(SLUG, "import re\n\n\ndef slugify", '''\
import re

_SEPARATORS = re.compile(r"[^a-z0-9]+")
_CAMEL = re.compile(r"([a-z0-9])([A-Z])")


def slugify'''), (SLUG, '''\
    out = re.sub(r"[^a-z0-9]+", "-", text.lower())
    return out.strip("-")
''', '''\
    return _SEPARATORS.sub("-", text.lower()).strip("-")
'''), (SLUG, '''\
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\\1_\\2", name)
    return re.sub(r"[^a-zA-Z0-9]+", "_", spaced).strip("_").lower()
''', '''\
    spaced = _CAMEL.sub(r"\\1_\\2", name)
    return _SEPARATORS.sub("_", spaced.lower()).strip("_")
''')],
     bad=[(SLUG, '_SEPARATORS = re.compile(r"[^a-z0-9]+")', '_SEPARATORS = re.compile(r"\\W+")')],
     loc=(SLUG, '_SEPARATORS = re.compile(r"\\W+")'),
     note="the shared pattern is \\W+ instead of [^a-z0-9]+: underscores and non-ASCII letters now stay in a slug",
     hidden='''\
from textkit.slug import slugify


def test_a_slug_has_only_a_to_z_digits_and_hyphens():
    assert slugify("snake_case name") == "snake-case-name"
    assert slugify("Cr\\u00e8me br\\u00fbl\\u00e9e") == "cr-me-br-l-e"
    assert slugify("__init__.py") == "init-py"
''')

pair("tk-table-none", "hidden_behaviour_change",
     "table: inline the one-line cell helper",
     "_text() was a two-line helper with a single caller. The conversion now sits in the comprehension that builds "
     "the cells, which reads top to bottom. No functional change.",
     change="refactor", base_ok=True,
     clean=[(TABLE, 'def _text(cell) -> str:\n    return "" if cell is None else str(cell)\n\n\n', ""),
            (TABLE, "    cells = [[_text(c) for c in row] for row in [headers] + rows]",
             '    cells = [["" if c is None else str(c) for c in row] for row in [headers] + rows]')],
     bad=[(TABLE, '    cells = [["" if c is None else str(c) for c in row] for row in [headers] + rows]',
           "    cells = [[str(c) for c in row] for row in [headers] + rows]")],
     loc=(TABLE, "    cells = [[str(c) for c in row] for row in [headers] + rows]"),
     note="a None cell printed as an empty cell; now it prints as 'None'",
     hidden='''\
from textkit.table import render


def test_a_missing_value_is_an_empty_cell():
    assert render([["a", None], ["b", 0]], ["k", "v"]).splitlines() == ["k | v", "--+--", "a |", "b | 0"]
''')

pair("tk-csv-join", "hidden_behaviour_change",
     "csvlite: decide quoting in one expression",
     "join_line set a flag in a loop over the special characters. The decision is now a single boolean "
     "expression. Refactor only; the quoting rules are the same.",
     change="refactor", base_ok=True,
     clean=[(CSV, '''\
        needs_quotes = text != text.strip()
        for ch in (sep, '"', "\\n", "\\r"):
            if ch in text:
                needs_quotes = True
''', '''\
        needs_quotes = text != text.strip() or any(ch in text for ch in (sep, '"', "\\n", "\\r"))
''')],
     bad=[(CSV, '''        needs_quotes = text != text.strip() or any(ch in text for ch in (sep, '"', "\\n", "\\r"))
''', '''        needs_quotes = text != text.strip() or sep in text or '"' in text
''')],
     loc=(CSV, "        needs_quotes = text != text.strip() or sep in text or '\"' in text"),
     note="a field with a line break is no longer quoted, so one record becomes two lines",
     hidden='''\
from textkit.csvlite import join_line


def test_a_field_with_a_line_break_is_quoted():
    assert join_line(["a\\nb", "c"]) == '"a\\nb",c'
    assert join_line(["x", "one\\r\\ntwo"]) == 'x,"one\\r\\ntwo"'
''')

pair("tk-indent-blank", "hidden_behaviour_change",
     "wrap: indent() as one join",
     "indent() appended to a list in an if/else. Rewritten as a single join over the lines. Same result.",
     change="refactor", base_ok=True,
     clean=[(WRAP, '''\
    out = []
    for line in text.split("\\n"):
        if line.strip():
            out.append(prefix + line)
        else:
            out.append(line)
    return "\\n".join(out)
''', '''\
    return "\\n".join(prefix + line if line.strip() else line for line in text.split("\\n"))
''')],
     bad=[(WRAP, "prefix + line if line.strip() else line for line", "prefix + line for line")],
     loc=(WRAP, '    return "\\n".join(prefix + line for line in text.split("\\n"))'),
     note="blank lines get the prefix too (trailing spaces, and '> ' on empty quote lines)",
     hidden='''\
from textkit.wrap import indent


def test_blank_lines_are_not_prefixed():
    assert indent("a\\n\\nb\\n", "  ") == "  a\\n\\n  b\\n"
    assert indent("a\\n   \\nb", "> ") == "> a\\n   \\n> b"
''')
