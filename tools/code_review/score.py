"""Score code-review runs (stdlib only): one row of metrics per run file, and paired comparisons between runs.

    python3 tools/code_review/score.py table <run.jsonl>...            # metrics per run
    python3 tools/code_review/score.py compare <base.jsonl> <new.jsonl> # paired comparison on the shared items

Intent to treat: a call with an error or no parsable verdict counts as a wrong answer in every rate (and as the
opposite of the gold label in MCC); how many there were is reported as "no_result". Positive class: FAIL (verify)
and BUG (change). Location: "located" = BUG verdict on the exact mutated line (primary); "near" = within 3 lines.
A comparison reports the exact McNemar test over items and the exact sign-flip test over problems (the items of one
problem, such as the neutral and bug change of one program, are one unit), the one to read.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "verification"))
import stats  # noqa: E402


EXCLUDED = {i for g in json.load(open(Path(__file__).with_name("excluded.json")))["groups"] for i in g["ids"]}


def rows(path: str) -> list[dict]:
    """The run's records, without the excluded items (excluded.json gives the reason)."""
    def base(r: dict) -> str:   # a change item's id is "<program id>/neutral" or "<program id>/bug"
        return r["id"].rsplit("/", 1)[0] if r.get("kind") == "change" else r["id"]
    return [r for r in map(json.loads, filter(str.strip, open(path))) if base(r) not in EXCLUDED]


def answered(r: dict) -> bool:
    return not r.get("error") and r.get("verdict") is not None and r.get("correct") is not None


def right(r: dict) -> bool:
    return answered(r) and bool(r["correct"])


def located(r: dict) -> bool:
    return answered(r) and r["gold"] == "BUG" and r["verdict"] == "BUG" and r.get("line") == r.get("bug_line")


def near(r: dict) -> bool:
    return answered(r) and bool(r.get("located"))


def group(r: dict) -> str:
    """The problem an item belongs to: stored by review.py, else read from the item id."""
    if r.get("group"):
        return r["group"]
    return re.sub(r"-(pass|fail)\d+$", "", r["id"].split("/")[0])


def share(k: int, n: int) -> float | None:
    return round(k / n, 4) if n else None


def mcc(rs: list[dict], positive: str) -> float | None:
    tp = sum(1 for r in rs if r["gold"] == positive and right(r))
    fn = sum(1 for r in rs if r["gold"] == positive and not right(r))
    tn = sum(1 for r in rs if r["gold"] != positive and right(r))
    fp = sum(1 for r in rs if r["gold"] != positive and not right(r))
    den = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return round((tp * tn - fp * fn) / den, 4) if den else None


def metrics(rs: list[dict]) -> dict:
    v = [r for r in rs if r["kind"] == "verify"]
    c = [r for r in rs if r["kind"] in ("change", "pr")]   # pr: a real change of a repository (Stage B)
    vf, vp = [r for r in v if r["gold"] == "FAIL"], [r for r in v if r["gold"] == "PASS"]
    cb, cn = [r for r in c if r["gold"] == "BUG"], [r for r in c if r["gold"] == "OK"]
    secs = sorted(r["seconds"] for r in rs if r.get("seconds") is not None)
    return dict(
        calls=len(rs), no_result=sum(not answered(r) for r in rs),
        verify_n=len(v), verify_acc=share(sum(map(right, v)), len(v)), verify_mcc=mcc(v, "FAIL"),
        sensitivity=share(sum(map(right, vf)), len(vf)), specificity=share(sum(map(right, vp)), len(vp)),
        change_n=len(c), change_acc=share(sum(map(right, c)), len(c)), change_mcc=mcc(c, "BUG"),
        false_alarm=share(sum(not right(r) for r in cn), len(cn)), caught=share(sum(map(right, cb)), len(cb)),
        located=share(sum(map(located, cb)), len(cb)), near=share(sum(map(near, cb)), len(cb)),
        median_s=secs[len(secs) // 2] if secs else None,
        out_tokens=sum(r.get("out_tokens") or 0 for r in rs),
    )


def compare(base: list[dict], new: list[dict], kind: str | None = None, key: str = "correct") -> dict:
    """On the items both runs contain: up = new right where base wrong, down = the reverse; McNemar over items and
    the sign-flip test over problems (per problem: new right count minus base right count)."""
    val = {"correct": right, "located": located, "near": near}[key]
    b = {r["id"]: r for r in base if kind is None or r["kind"] == kind}
    n = {r["id"]: r for r in new if kind is None or r["kind"] == kind}
    both = sorted(set(b) & set(n))
    if key in ("located", "near"):
        both = [i for i in both if b[i]["gold"] == "BUG"]
    up = sum(1 for i in both if val(n[i]) and not val(b[i]))
    down = sum(1 for i in both if val(b[i]) and not val(n[i]))
    per: dict[str, int] = {}
    for i in both:
        per[group(b[i])] = per.get(group(b[i]), 0) + int(val(n[i])) - int(val(b[i]))
    return dict(items=len(both), problems=len(per), up=up, down=down,
                p_items=round(stats.mcnemar_exact(up, down), 6) if up + down else 1.0,
                p_problems=round(stats.signflip_p(list(per.values())), 6),
                base=share(sum(val(b[i]) for i in both), len(both)), new=share(sum(val(n[i]) for i in both), len(both)))


COLS = ["calls", "no_result", "verify_acc", "verify_mcc", "sensitivity", "specificity", "change_acc", "change_mcc",
        "false_alarm", "caught", "located", "near", "median_s", "out_tokens"]


def main(argv: list[str]) -> int:
    if argv[0] == "table":
        print("run | " + " | ".join(COLS))
        for p in argv[1:]:
            m = metrics(rows(p))
            print(Path(p).stem + " | " + " | ".join(str(m[c]) for c in COLS))
    elif argv[0] == "compare":
        base, new = rows(argv[1]), rows(argv[2])
        for kind, key in (("verify", "correct"), ("change", "correct"), ("change", "located"), ("pr", "correct"),
                          (None, "correct")):
            print(kind or "all", key, compare(base, new, kind, key))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
