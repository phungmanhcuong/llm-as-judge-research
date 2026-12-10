"""Line edits for building code changes with a known answer (stdlib only, no model calls).

Two kinds of edit, both applied to one line of a program:
  neutral  meant to keep the behaviour: swap the operands of a comparison between two simple operands
           (`a < b` -> `b > a`), rewrite `x += k` as `x = x + k`, or rename one identifier everywhere
  bug      meant to change it: flip a comparison's strictness, flip == and !=, swap and/or, swap min/max,
           shift an integer literal by one, drop a `+ 1` / `- 1`
No edit is trusted by its kind: every changed program is run on the hidden tests, and a "neutral" change counts only
if every test still passes, a "bug" change only if a test fails (tools/code_review/build.py).
"""

from __future__ import annotations

import random
import re

SIMPLE = r"[A-Za-z_][\w]*(?:\[[\w+\-]+\])?|\d+"  # a name, a name[index] or a number
CMP_SWAP = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "==": "==", "!=": "!="}
STRICT = {"<": "<=", "<=": "<", ">": ">=", ">=": ">"}
CMP = re.compile(rf"(?<![\w\]\.])({SIMPLE})\s*(<=|>=|==|!=|<(?![<=])|>(?![>=]))\s*({SIMPLE})(?![\w\[\(\.])")
PY_KEYWORDS = {"and", "or", "not", "in", "is", "if", "else", "for", "while", "return", "def", "class", "lambda",
               "True", "False", "None", "import", "from", "as", "with", "try", "except", "pass", "break", "continue",
               "global", "nonlocal", "yield", "del", "assert", "raise", "elif", "finally", "print", "range", "len",
               "int", "str", "list", "dict", "set", "map", "input", "sys", "self", "min", "max", "sum", "abs"}
CPP_KEYWORDS = {"int", "long", "double", "char", "bool", "void", "auto", "const", "return", "if", "else", "for", "while",
                "using", "namespace", "std", "include", "main", "vector", "string", "true", "false", "struct", "class",
                "cin", "cout", "endl", "ll", "sizeof", "static", "break", "continue", "template", "typename", "pair",
                "map", "set", "min", "max", "abs", "swap", "sort", "begin", "end", "size", "push_back", "first",
                "second", "unsigned", "short", "signed", "inline", "operator", "new", "delete", "this", "printf",
                "scanf", "define", "ios", "tie", "nullptr", "array", "deque", "queue", "priority_queue", "stack"}


def skip_line(line: str, lang: str) -> bool:
    s = line.strip()
    return (not s or s.startswith(("#", "//", "import ", "from ", "using ", "template", "typedef"))
            or (lang == "cpp17" and ("<<" in s or ">>" in s or "cout" in s or "cin" in s)))


def neutral_edits(code: str, lang: str) -> list[dict]:
    """Every candidate neutral edit: (kind, line number from 1, new line); renames come last."""
    out = []
    lines = code.split("\n")
    for i, line in enumerate(lines):
        if skip_line(line, lang):
            continue
        for m in CMP.finditer(line):
            a, op, b = m.groups()
            if a == b or (a.isdigit() and b.isdigit()):
                continue
            new = line[:m.start()] + f"{b} {CMP_SWAP[op]} {a}" + line[m.end():]
            out.append(dict(kind="swap operands", line=i + 1, new=new))
        m = re.match(r"^(\s*)([A-Za-z_]\w*)\s*\+=\s*(\d+)\s*(;?)\s*$", line)
        if m:
            ind, name, k, semi = m.groups()
            out.append(dict(kind="expand +=", line=i + 1, new=f"{ind}{name} = {name} + {k}{semi}"))
    return out


def rename_candidates(code: str, lang: str) -> list[str]:
    """Identifiers safe to rename by whole word: assigned somewhere, never an attribute, a keyword argument or in a
    string, and not a keyword or library name."""
    keywords = PY_KEYWORDS if lang == "python3" else CPP_KEYWORDS
    stripped = re.sub(r"\"(?:[^\"\\\n]|\\.)*\"|'(?:[^'\\\n]|\\.)*'", '""', code)
    names = set(re.findall(r"\b([a-z_][a-z0-9_]{1,})\s*=(?!=)", stripped))
    bad = set(re.findall(r"\.([A-Za-z_]\w*)", stripped)) | set(re.findall(r"[(,]\s*([A-Za-z_]\w*)\s*=(?!=)", stripped))
    in_strings = set(re.findall(r"[A-Za-z_]\w*", " ".join(re.findall(r"\"[^\"\n]*\"|'[^'\n]*'", code))))
    return sorted(n for n in names - bad - keywords - in_strings if code.count(n) >= 2)


def rename(code: str, old: str, new: str) -> str:
    return re.sub(rf"(?<![\w.]){re.escape(old)}\b", new, code)


def bug_edits(code: str, lang: str) -> list[dict]:
    out = []
    for i, line in enumerate(code.split("\n")):
        if skip_line(line, lang):
            continue
        for m in CMP.finditer(line):
            a, op, b = m.groups()
            if op in STRICT:
                out.append(dict(kind="comparison strictness", line=i + 1,
                                new=line[:m.start(2)] + STRICT[op] + line[m.end(2):]))
            elif op in ("==", "!="):
                out.append(dict(kind="equality flipped", line=i + 1,
                                new=line[:m.start(2)] + ("!=" if op == "==" else "==") + line[m.end(2):]))
        pairs = [(" and ", " or "), (" or ", " and ")] if lang == "python3" else [("&&", "||"), ("||", "&&")]
        for a, b in pairs + [("min(", "max("), ("max(", "min(")]:
            j = line.find(a)
            if j >= 0 and not line[max(0, j - 1):j].isalnum():
                out.append(dict(kind=f"{a.strip()} -> {b.strip()}", line=i + 1, new=line[:j] + b + line[j + len(a):]))
        for m in re.finditer(r"([+\-])\s*1(?![\w.])", line):
            out.append(dict(kind=f"dropped {m.group(1)} 1", line=i + 1, new=line[:m.start()].rstrip() + line[m.end():]))
        for m in re.finditer(r"(?<![\w.\[])([0-2])(?![\w.\]])", line):
            if "=" in line or "return" in line or "(" in line:
                k = int(m.group(1))
                new = line[:m.start()] + str(k + 1) + line[m.end():]
                out.append(dict(kind="literal + 1", line=i + 1, new=new))
    return out


def apply(code: str, edits: list[dict]) -> str:
    lines = code.split("\n")
    for e in edits:
        lines[e["line"] - 1] = e["new"]
    return "\n".join(lines)


def plan_pair(code: str, lang: str, rng: random.Random, n_neutral: int = 2) -> list[tuple[list[dict], dict]]:
    """Candidate (neutral edits, bug edit) plans in random order: the neutral edits sit on distinct lines and the bug
    on a line none of them touches. The caller tries them in order until the tests confirm both programs."""
    neutral = neutral_edits(code, lang)
    bugs = bug_edits(code, lang)
    rng.shuffle(neutral)
    rng.shuffle(bugs)
    plans = []
    for bug in bugs:
        chosen, used = [], {bug["line"]}
        for e in neutral:
            if e["line"] not in used:
                chosen.append(e)
                used.add(e["line"])
            if len(chosen) == n_neutral:
                break
        plans.append((chosen, bug))
    return plans
