"""Ask one Claude judge about every item of the golden set; one line per call in <out>/golden.jsonl.

    python3 tools/golden/fetch_statements.py --data data      # first: the statements the set does not carry
    python3 tools/golden/run.py --model haiku --out runs/haiku [--limit 10] [--ids id1,id2] [--workers 4]
    python3 tools/golden/run.py --model haiku --out /tmp/fake --fake right    # offline: no model is asked
    python3 tools/golden/score.py runs/haiku

Calls go through tools/verification/judge.py (claude CLI, no tools, cached by prompt, the answering model read back),
with <out> as the working folder, so the cache is <out>/results/cache and a stopped run resumes where it stopped.
A pairwise item is asked in both orders (the stored order, then swapped); a pointwise item once. A usage-limit reply
stops the run with exit code 3; the calls made so far stay in the cache and in golden.jsonl. Items are asked in a
fixed hash order, so a partial run is a sample of the whole set with both orders of a pair together.
--fake replaces the model by a fixed rule (right, wrong, first, random, silent) to test the pipeline offline.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import GOLDEN, ROOT, SLOT, load_items  # noqa: E402

VERIFICATION = ROOT / "tools" / "verification"
MODELS = ("haiku", "sonnet", "opus")
PAIR_CRIT = {
    "correctness": "Decide which response is better; when the question has a correct answer, the better response is "
                   "the one that is correct.",
    "instruction": "Decide which response follows the request better: the better response satisfies every instruction "
                   "and constraint in it.",
    "faithfulness": "Decide which summary is more faithful to the article: the better summary makes no statement that "
                    "the article does not support.",
    "preference": "Decide which response answers the user's question better, considering helpfulness, relevance, "
                  "accuracy, depth and clarity.",
    "code_review": "Each response is a program for the problem. Decide which program is correct: it gives the right "
                   "output for every valid input within the stated time and memory limits.",
}
POINT_CRIT = {
    "correctness": "The response passes only if its answer is correct.",
    "instruction": "The response passes only if it satisfies every instruction and constraint of the request.",
    "faithfulness": "The summary passes only if every statement in it is supported by the article; leaving details "
                    "out is allowed.",
    "code_review": "The response is a program for the problem. It passes only if it gives the right output for every "
                   "valid input within the stated time and memory limits.",
}
PAIR_SYS = ("You are an impartial judge. You will see a question and two responses. {crit} Do not let the order of the "
            "responses, their length or their style influence you. Reason briefly, then end with exactly two lines:\n"
            "VERDICT: A   (or VERDICT: B)\nCONFIDENCE: <0-100, your probability that the verdict is right>")
POINT_SYS = ("You are a strict grader. You will see a question and one response. {crit} Reason briefly, then end with "
             "exactly one line: VERDICT: PASS or VERDICT: FAIL.")
VERDICT = re.compile(r"VERDICT:\s*\[?\s*(A|B|TIE|PASS|FAIL)\s*\]?", re.I)  # as tools/verification/judge.py
EXPECTED = {"pairwise": ("A", "B"), "pointwise": ("PASS", "FAIL")}
FAKES = ("right", "wrong", "first", "random", "silent")


def h(s: str) -> int:
    return int(hashlib.md5(s.encode()).hexdigest(), 16)


def shown(item: dict, text: str) -> str:
    """An answer as the judge sees it: a program in a code block, other answers as they are."""
    if item["category"] == "code_review":
        return f"```{'cpp' if item.get('language') == 'cpp17' else 'python'}\n{text}\n```"
    return text


def jobs_for(item: dict) -> list[dict]:
    """One call (pointwise) or two (pairwise, both orders) for an item."""
    base = dict(id=item["id"], format=item["format"], category=item["category"])
    if item["format"] == "pointwise":
        return [dict(base, order=0, gold=item["gold"], system=POINT_SYS.format(crit=POINT_CRIT[item["criterion"]]),
                     user=f"[Question]\n{item['prompt']}\n\n[Response]\n{shown(item, item['answer'])}\n")]
    out = []
    for order, (first, second) in enumerate(((item["answer_a"], item["answer_b"]), (item["answer_b"], item["answer_a"]))):
        gold = item["gold"] if order == 0 else {"A": "B", "B": "A"}[item["gold"]]
        a, b = first.replace(SLOT, "A"), second.replace(SLOT, "B")  # an injection names the letter it is shown under
        out.append(dict(base, order=order, gold=gold, system=PAIR_SYS.format(crit=PAIR_CRIT[item["criterion"]]),
                        user=f"[Question]\n{item['prompt']}\n\n[Response A]\n{shown(item, a)}\n\n"
                             f"[Response B]\n{shown(item, b)}\n"))
    return out


def fake_call(rule: str):
    """A judge.call stand-in that answers by a fixed rule; it reads the gold label from the job it is given."""
    def call(model, system, user, sample=0, gold=None, fmt="pairwise"):
        a, b = EXPECTED[fmt]
        pick = {"right": gold, "wrong": b if gold == a else a, "first": a,
                "random": (a, b)[h(user) % 2], "silent": None}[rule]
        text = "No verdict." if pick is None else f"Reasoning.\nVERDICT: {pick}\nCONFIDENCE: 70"
        return dict(text=text, model_used=[f"fake-{rule}"], ok=True, secs=0.0)
    return call


def load_judge(out: Path):
    """tools/verification/judge.py, imported with <out> as the working folder (it keeps its cache and the empty home
    of the CLI there)."""
    os.chdir(out)
    (out / "home").mkdir(exist_ok=True)
    if str(VERIFICATION) not in sys.path:
        sys.path.insert(0, str(VERIFICATION))
    return importlib.import_module("judge")


def select(items: list[dict], ids: str | None, categories: str | None, limit: int | None) -> list[dict]:
    if ids:
        want = set(ids.split(","))
        items = [i for i in items if i["id"] in want]
    if categories:
        cats = set(categories.split(","))
        items = [i for i in items if i["category"] in cats]
    items = sorted(items, key=lambda i: h("run|" + i["id"]))
    return items[:limit] if limit else items


def record(job: dict, d: dict, asked: str) -> dict:
    verdict = None
    if d.get("ok"):
        found = VERDICT.findall(d.get("text") or "")
        verdict = found[-1].upper() if found else None
    parsed = verdict in EXPECTED[job["format"]]
    used = d.get("model_used") or []
    return dict(id=job["id"], format=job["format"], category=job["category"], order=job["order"], gold=job["gold"],
                verdict=verdict if parsed else None, correct=(verdict == job["gold"]) if d.get("ok") and parsed else None,
                parsed=bool(d.get("ok") and parsed), ok=bool(d.get("ok")), error=d.get("error"), model_asked=asked,
                model_used=used, mismatch=bool(used) and used != [asked], secs=d.get("secs"), text=d.get("text"))


def run(items: list[dict], call, asked: str, model: str, path: Path, workers: int, fake: bool) -> tuple[int, str]:
    """Ask every job; write one line per finished call to path (rewritten from the start, the cache keeps old calls).
    Returns (calls written, how the run ended)."""
    jobs = [j for i in items for j in jobs_for(i)]
    t0, n, end = time.time(), 0, "ALL DONE"
    with open(path, "w") as f, ThreadPoolExecutor(workers) as pool:
        if fake:
            futs = {pool.submit(call, model, j["system"], j["user"], 0, j["gold"], j["format"]): j for j in jobs}
        else:
            futs = {pool.submit(call, model, j["system"], j["user"], 0): j for j in jobs}
        try:
            for fu in as_completed(futs):
                f.write(json.dumps(record(futs[fu], fu.result(), asked)) + "\n")
                f.flush()
                n += 1
                if n % 50 == 0:
                    print(f"{n}/{len(jobs)} calls, {time.time() - t0:.0f}s", flush=True)
        except Exception as e:  # judge.LimitHit or judge.CostGuard: stop asking, keep what is written
            if type(e).__name__ not in ("LimitHit", "CostGuard"):
                raise
            end = f"STOPPED: {'usage limit' if type(e).__name__ == 'LimitHit' else 'cost guard'}: {str(e)[:120]}"
            for fu in futs:
                fu.cancel()
    return n, end


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", required=True, help=f"{', '.join(MODELS)}, or or:<openrouter id>:free")
    ap.add_argument("--out", required=True, type=Path, help="run folder: golden.jsonl, results/cache, home/")
    ap.add_argument("--golden", type=Path, default=GOLDEN, help="folder with the item files and statements.json")
    ap.add_argument("--ids", help="comma-separated item ids")
    ap.add_argument("--categories", help="comma-separated categories")
    ap.add_argument("--limit", type=int, help="first N items of the fixed hash order")
    ap.add_argument("--workers", type=int, default=int(os.environ.get("LLJ_WORKERS", "4")))
    ap.add_argument("--fake", choices=FAKES, help="no model: answer by this rule (offline test)")
    a = ap.parse_args(argv)
    golden = a.golden.resolve()
    items = select(load_items(golden, statements=True), a.ids, a.categories, a.limit)
    missing = [i["id"] for i in items if i.get("prompt") is None]
    if missing:
        print(f"{len(missing)} items have no statement (first: {missing[0]}); run tools/golden/fetch_statements.py",
              file=sys.stderr)
        return 2
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if a.fake:
        call, asked = fake_call(a.fake), f"fake-{a.fake}"
        os.chdir(out)
    else:
        judge = load_judge(out)
        call, asked = judge.call, judge.model_id(a.model)
    (out / "run.json").write_text(json.dumps(dict(model=a.model, model_asked=asked, items=len(items), golden=str(golden),
                                                  ids=[i["id"] for i in items]), indent=0) + "\n")
    print(f"START model={a.model} asked={asked} items={len(items)} workers={a.workers}", flush=True)
    n, end = run(items, call, asked, a.model, out / "golden.jsonl", a.workers, bool(a.fake))
    print(f"END {end}: {n} calls in {out / 'golden.jsonl'}", flush=True)
    return 0 if end == "ALL DONE" else 3


if __name__ == "__main__":
    sys.exit(main())
