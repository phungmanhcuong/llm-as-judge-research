"""Rebuild the problem statements the golden set does not redistribute, into golden/statements.json (git-ignored).

Programming-contest statements (Codeforces, LeetCode, AtCoder) belong to the sites. An item that uses one has
`prompt: null` and `prompt_ref` = {key, url, sha256, ...}. This script writes key -> text for every such item, and
only a text whose SHA-256 equals the item's is written, so a judge always sees what the label was made for.

    python3 tools/golden/fetch_statements.py --data data                   # JudgeBench and CodeJudgeBench items
    python3 tools/golden/fetch_statements.py --ladder <ladder root>        # code_review: the task texts of the runs
    python3 tools/golden/fetch_statements.py --codeforces cf.jsonl --leetcode lc.jsonl   # code_review, from the
                                                                           # public datasets the ladder was built from

--data is the folder of tools/verification/fetch_data.py. --ladder is a model-ladder folder (runs/<setting>/<ladder>/
<tag>/prompt.txt). --codeforces takes rows of open-r1/codeforces and --leetcode rows of newfacade/LeetCodeDataset,
exported as JSON lines; the task text is formatted as the ladder formatted it. The 16 problems of the older hard ladder
("hard-old") were written up by hand for that ladder, so they can be rebuilt only with --ladder; for the others the
url in prompt_ref names the problem. Exit code 1 when an item still has no statement.
"""

from __future__ import annotations

import argparse
import ast
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import GOLDEN, load_items, read_jsonl, sha  # noqa: E402

OUT_NAME = "statements.json"

CPP_ASK = ("Write a complete C++17 program that reads stdin and writes stdout, within the limits above.\n"
           "Return ONLY the program inside one ```cpp code block.\n")
PY_ASK = ("Write a complete Python 3 program that reads from stdin and writes to stdout.\n"
          "It must run inside the time and memory limits above.\n"
          "Return ONLY the program inside one ```python code block.\n")


def _txt(v) -> str:
    return v if isinstance(v, str) and v.strip() and v.strip().lower() != "nan" else ""


def codeforces_prompt(p: dict, lang: str) -> str:
    """The ladder's task text for one open-r1/codeforces row; lang 'cpp' (hard ladder) or 'py' (easy ladder)."""
    examples = p.get("examples")
    if isinstance(examples, str):
        try:
            examples = ast.literal_eval(examples)
        except (ValueError, SyntaxError):
            examples = []
    ex = "".join(f"\nInput\n{e['input']}\nOutput\n{e['output']}\n" for e in (examples or [])[:3])
    note = _txt(p.get("note"))
    return (f"Solve this competitive programming problem.\n\n# {p['title']}\n\n"
            f"Time limit: {float(p['time_limit']):g} s   Memory limit: {int(float(p['memory_limit']))} MB\n\n"
            f"## Statement\n{p['description']}\n\n## Input\n{p['input_format']}\n\n## Output\n{p['output_format']}\n"
            + (f"\n## Note\n{note}\n" if note else "") + (f"\n## Examples{ex}" if ex else "") + "\n\n"
            + (CPP_ASK if lang == "cpp" else PY_ASK))


def leetcode_prompt(title: str, statement: str, starter: str) -> str:
    """The ladder's task text for one LeetCode problem."""
    return (f"Solve this LeetCode problem in Python 3.\n\n# {title}\n\n{statement}\n\n"
            f"Starter code:\n```python\n{starter}\n```\n\n"
            "Write the complete class Solution, standard library only. As on LeetCode, typing, collections, heapq, math,\n"
            "bisect, itertools and functools are already imported (with `from ... import *`).\n"
            "Return ONLY the code inside one ```python code block.\n")


def from_data(data: Path) -> dict[str, str]:
    """key -> text for JudgeBench and CodeJudgeBench items, from the fetched datasets."""
    import build  # the same prompt functions the builder used
    out = {}
    for split in ("gpt", "claude"):
        path = data / f"judgebench_{split}.jsonl"
        if path.exists():
            out.update({f"judgebench:{r['pair_id']}": build.jb_prompt(r) for r in read_jsonl(path)})
    path = data / "codejudgebench.jsonl"
    if path.exists():
        out.update({f"codejudgebench:{r['question_id']}": build.cjb_prompt(r) for r in read_jsonl(path)})
    return out


def from_ladder(ladder: Path, refs: list[dict]) -> dict[str, str]:
    out = {}
    for ref in refs:
        for f in sorted(glob.glob(f"{ladder}/runs/*/{ref['ladder']}/{ref['tag']}/prompt.txt")):
            out.setdefault(ref["key"], Path(f).read_text())
    return out


def from_pools(codeforces: Path | None, leetcode: Path | None, refs: list[dict]) -> dict[str, str]:
    cf = {r["id"]: r for r in read_jsonl(codeforces)} if codeforces else {}
    lc = {r["task_id"]: r for r in read_jsonl(leetcode)} if leetcode else {}
    out = {}
    for ref in refs:
        if ref["platform"] == "codeforces" and ref["problem"] in cf and ref["ladder"] in ("easy", "hard-new"):
            out[ref["key"]] = codeforces_prompt(cf[ref["problem"]], "py" if ref["ladder"] == "easy" else "cpp")
        elif ref["platform"] == "leetcode" and ref["problem"] in lc:
            r = lc[ref["problem"]]
            out[ref["key"]] = leetcode_prompt(r["task_id"].replace("-", " ").title(), r["problem_description"],
                                              r["starter_code"])
    return out


def collect(items: list[dict], found: dict[str, str], have: dict[str, str]) -> tuple[dict[str, str], list[str], list[str]]:
    """(statements whose hash matches, keys still missing, keys whose text has another hash)."""
    refs = {i["prompt_ref"]["key"]: i["prompt_ref"] for i in items if i.get("prompt_ref")}
    out = {k: v for k, v in have.items() if k in refs and sha(v) == refs[k]["sha256"]}
    wrong = []
    for k, ref in refs.items():
        if k in out or k not in found:
            continue
        if sha(found[k]) == ref["sha256"]:
            out[k] = found[k]
        else:
            wrong.append(k)
    missing = sorted(k for k in refs if k not in out)
    return dict(sorted(out.items())), missing, sorted(wrong)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--golden", type=Path, default=GOLDEN, help="folder with the item files")
    ap.add_argument("--data", type=Path, help="datasets fetched by tools/verification/fetch_data.py")
    ap.add_argument("--ladder", type=Path, help="model-ladder folder with runs/")
    ap.add_argument("--codeforces", type=Path, help="open-r1/codeforces rows as JSON lines")
    ap.add_argument("--leetcode", type=Path, help="newfacade/LeetCodeDataset rows as JSON lines")
    a = ap.parse_args(argv)
    items = load_items(a.golden, statements=False)
    refs = [i["prompt_ref"] for i in items if i.get("prompt_ref")]
    ladder_refs = list({r["key"]: r for r in refs if "ladder" in r}.values())
    found: dict[str, str] = {}
    if a.data:
        found.update(from_data(a.data))
    if a.ladder:
        found.update(from_ladder(a.ladder, ladder_refs))
    if a.codeforces or a.leetcode:
        found.update({k: v for k, v in from_pools(a.codeforces, a.leetcode, ladder_refs).items() if k not in found})
    path = a.golden / OUT_NAME
    have = json.loads(path.read_text()) if path.exists() else {}
    out, missing, wrong = collect(items, found, have)
    path.write_text(json.dumps(out, indent=0, ensure_ascii=False) + "\n")
    print(f"{len(out)} statements in {path}; {len(missing)} missing; {len(wrong)} found with another hash")
    for k in wrong:
        print("other hash (not written):", k)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
