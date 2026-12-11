"""Remove comments that name a model or claim correctness from code shown to a judge.

A code-review item must be judged on the code alone. A comment such as "verified against all tests" or "written by
<model>" tells the judge the answer or the author, so the whole comment is dropped; every other comment stays.
The label is always confirmed on the cleaned text, and the hash of the original file is kept in the item.
"""

from __future__ import annotations

import io
import re
import tokenize

MODEL = (r"claude|anthropic|fable|opus|sonnet|haiku|muse|ember|openai|chatgpt|\bgpt\b|gpt-\d|gemini|llama|copilot|"
         r"language model|\bllm\b|as an ai\b|\bai[- ]generated")
CLAIM = (r"\bverified\b|\bverify\b|\btested\b|\bpasse[sd]\b|\baccepted\b|\bis correct\b|\bcorrectness\b|\bproven\b|"
         r"\bproof\b|\bguarantee[sd]?\b|\ball tests\b|\bstress[- ]test|\bbrute[- ]force check|\bdouble[- ]check|"
         r"\bworks\b|\bbug[- ]free\b|\bknown bug\b|\bwrong answer\b|\bincorrect\b|\bfails?\b|\bTLE\b|\bWA\b|\bAC\b")
FLAG = re.compile(f"(?:{MODEL})|(?:{CLAIM})", re.I)
CASED = re.compile(r"\bTLE\b|\bWA\b|\bAC\b")  # verdict abbreviations count only in capitals


def flagged(comment: str) -> bool:
    """True when the comment names a model or makes a claim about correctness or test results."""
    for m in FLAG.finditer(comment):
        word = m.group(0)
        if word.upper() in ("TLE", "WA", "AC") and not CASED.fullmatch(word):
            continue
        return True
    return False


def _python(code: str) -> tuple[str, int]:
    """Drop flagged '#' comments. The tokenizer finds them, so a '#' inside a string is never touched."""
    drop: list[tuple[int, int]] = []  # (line index, column) of each flagged comment
    try:
        for tok in tokenize.generate_tokens(io.StringIO(code).readline):
            if tok.type == tokenize.COMMENT and flagged(tok.string):
                drop.append((tok.start[0] - 1, tok.start[1]))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return code, 0  # not tokenizable: leave the file as it is (its label is still confirmed on this text)
    lines = code.split("\n")
    for row, col in drop:
        lines[row] = lines[row][:col].rstrip()
    return "\n".join(lines), len(drop)


def _c_like(code: str) -> tuple[str, int]:
    """Drop flagged // and /* */ comments with a small scanner that skips string and character literals."""
    out: list[str] = []
    i, n, removed = 0, len(code), 0
    while i < n:
        ch = code[i]
        if ch in "\"'":
            j = i + 1
            while j < n and code[j] != ch:
                j += 2 if code[j] == "\\" else 1
            out.append(code[i:j + 1])
            i = j + 1
        elif code.startswith("//", i):
            j = code.find("\n", i)
            j = n if j < 0 else j
            if flagged(code[i:j]):
                removed += 1
                while out and out[-1] in (" ", "\t"):
                    out.pop()
            else:
                out.append(code[i:j])
            i = j
        elif code.startswith("/*", i):
            j = code.find("*/", i + 2)
            j = n if j < 0 else j + 2
            if flagged(code[i:j]):
                removed += 1
            else:
                out.append(code[i:j])
            i = j
        else:
            out.append(ch)
            i += 1
    return "".join(out), removed


def clean(code: str, language: str) -> tuple[str, int]:
    """(code without flagged comments, number of comments removed). language: 'python3' or 'cpp17'."""
    return _python(code) if language.startswith("python") else _c_like(code)
