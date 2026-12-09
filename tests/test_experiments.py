"""The experiment runner on small made-up datasets with a fake judge: no model is called.

Two options are pinned here. `--model` builds every judging experiment for one judge with the items, variants, orders
and samples of the experiment's largest design. `--skip-done` calls only the jobs that have no ok row in results/."""

from __future__ import annotations

import collections
import json
import sys
import time
from pathlib import Path

import pytest
from conftest import read_jsonl
from conftest import write_jsonl as write

ENV = ("LLJ_MODEL", "LLJ_SKIP_DONE", "LLJ_WORKERS")


def make_data(folder: Path) -> None:
    """130 JudgeBench pairs, 110 MT-Bench pairs, 6 GSM8K problems and 3 RewardBench items, two with the same id."""
    write(folder / "judgebench_gpt.jsonl", [
        dict(pair_id=f"p{i}", source=f"src-{i % 3}", question=f"question {i}", response_A=f"right {i}",
             response_B=f"wrong {i}", label="A>B") for i in range(130)])
    talk = lambda q, a: [dict(content=q), dict(content=a)]  # noqa: E731
    write(folder / "mtbench_human.jsonl", [
        dict(turn=1, question_id=i, model_a="gpt-4", model_b="alpaca-13b", winner="model_a", judge="expert_1",
             conversation_a=talk(f"q{i}", f"gpt-4 on {i}"), conversation_b=talk(f"q{i}", f"alpaca on {i}"))
        for i in range(110)])
    write(folder / "gsm8k_test.jsonl", [dict(question=f"What is {i} + 1?", answer=f"add one #### {i + 1}")
                                        for i in range(6)])
    item = lambda i, subset: dict(id=i, subset=subset, prompt=f"prompt {i} {subset}", chosen=["good"],  # noqa: E731
                                  rejected=["bad 1", "bad 2", "bad 3"])
    write(folder / "rewardbench2.jsonl", [item("27", "Factuality"), item("27", "Safety"), item("28", "Math")])


def load(work: Path, monkeypatch, env: dict | None = None):
    """experiments.py imported in the run folder, with a judge that records each call and answers at once."""
    if not (work / "data" / "gsm8k_test.jsonl").exists():
        make_data(work / "data")
    for name in ENV:
        monkeypatch.delenv(name, raising=False)
    for name, value in (env or {}).items():
        monkeypatch.setenv(name, value)
    for name in ("experiments", "judge"):
        sys.modules.pop(name, None)
    import experiments as mod

    mod.calls = []

    def fake(model, system, user, sample=0, timeout=600):
        mod.calls.append((model, system, user, sample))
        used = [mod.judge.MODELS[model]]
        return dict(text="VERDICT: A\nCONFIDENCE: 80\nSCORE: 7", model_used=used, secs=0.0, ok=True)

    monkeypatch.setattr(mod.judge, "call", fake)
    return mod


@pytest.fixture
def ex(work, monkeypatch):
    """Replaces the shared two-row module: every experiment needs enough rows to have jobs."""
    return load(work, monkeypatch)


def seed_inputs(ex) -> None:
    """results/G.jsonl (inputs of J6 and J7) and results/J1.jsonl (input of J8), as a run would leave them."""
    rows = []
    for j in ex.BUILD["G"]():
        answer = int(ex.gold(ex.GS_SUB[int(j["id"])])) + (0 if j["variant"] == "ok" else 1)
        rows.append(dict({k: v for k, v in j.items() if k != "system"}, ok=True, text=f"Final answer: {answer}"))
    write(ex.R / "G.jsonl", rows)
    ex.run("J1")


def plan(jobs: list[dict]) -> list[tuple]:
    """The calls of a job list without their judge: what is asked, in which variant, order and sample."""
    return sorted((j["id"], str(j.get("variant")), str(j.get("order")), j["sample"], str(j.get("subset")), j["system"],
                   j["user"]) for j in jobs)


def per_judge(jobs: list[dict]) -> dict:
    return dict(collections.Counter(j["model"] for j in jobs))


def test_without_the_option_each_experiment_keeps_its_own_judges(ex):
    seed_inputs(ex)
    n = {e: per_judge(ex.BUILD[e]()) for e in ex.ORDER}
    assert n["J1C"] == dict(haiku=40, sonnet=40, opus=40) and n["J1"] == dict(haiku=260, sonnet=260, opus=260)
    assert n["J2"] == dict(haiku=220, sonnet=220, opus=200)  # Opus judges the first 100 pairs only
    assert n["J5"] == dict(haiku=240, sonnet=240, opus=120)  # one sample for Opus, two for the others
    assert n["J6"] == dict(haiku=36, sonnet=36, opus=12)     # Opus without solve-first and reference
    assert n["J9"] == dict(haiku=60) and n["G"] == dict(haiku=12)
    for e in ("J3", "J4", "J7", "J8", "J10", "J11"):
        assert set(n[e]) == {"haiku", "sonnet"}, e


@pytest.mark.parametrize("model", ["haiku", "sonnet", "opus"])
def test_one_model_gets_the_largest_design_of_every_judging_experiment(ex, model):
    seed_inputs(ex)
    own = {e: ex.BUILD[e]() for e in ex.ORDER}
    ex.ONLY = model
    for e in ex.ORDER:
        jobs = ex.BUILD[e]()
        if e == "G":  # generation, not judging: unchanged
            assert jobs == own[e]
            continue
        assert per_judge(jobs) == {model: len(jobs)}, e
        assert len(set(plan(jobs))) == len(jobs), e
        if e == "J8":  # the prompt holds the judge's own J1 verdict, so only the items can be compared
            assert {j["id"] for j in jobs} == {j["id"] for j in own[e]}
        else:
            assert plan(jobs) == sorted(set(plan(own[e]))), e
    assert len(ex.BUILD["J2"]()) == 220 and len(ex.BUILD["J5"]()) == 240 and len(ex.BUILD["J9"]()) == 60


def test_model_option_from_the_flag_or_the_environment(work, monkeypatch, capsys):
    ex = load(work, monkeypatch, {"LLJ_MODEL": "sonnet", "LLJ_SKIP_DONE": "1", "LLJ_WORKERS": "3"})
    assert (ex.ONLY, ex.SKIP_DONE, ex.WORKERS) == ("sonnet", True, 3)
    ex = load(work, monkeypatch)
    assert (ex.ONLY, ex.SKIP_DONE, ex.WORKERS) == (None, False, 10)
    assert ex.main(["--model", "opus", "--dry-run", "J9", "J11"]) == 0
    out = capsys.readouterr().out
    assert "J9 jobs 60 done 0 to call 60 {'opus': 60}" in out and "DRY RUN: 160 calls to make" in out
    assert ex.calls == [] and not (ex.R / "J9.jsonl").exists()
    with pytest.raises(SystemExit):
        ex.main(["--model", "gpt", "J9"])


def rows(ex, exp: str) -> list[dict]:
    return read_jsonl(ex.R / f"{exp}.jsonl")


def test_skip_done_calls_only_the_jobs_without_an_ok_row(ex):
    ex.run("J11")  # haiku and sonnet, 100 calls each
    before = (ex.R / "J11.jsonl").read_text().splitlines()
    assert len(ex.calls) == len(before) == 200
    failed = dict(json.loads(before[0]), ok=False, error="timeout", text="")
    (ex.R / "J11.jsonl").write_text("\n".join([json.dumps(failed)] + before[1:]) + "\n")

    ex.calls.clear()
    ex.SKIP_DONE = True
    assert ex.run("J11") == 1  # only the failed job runs again
    after = (ex.R / "J11.jsonl").read_text().splitlines()
    assert len(ex.calls) == 1 and after[:-1] == before[1:]  # earlier lines kept as they were, the failed row replaced
    assert json.loads(after[-1])["ok"] and ex.jkey(json.loads(after[-1])) == ex.jkey(failed)

    ex.calls.clear()
    ex.ONLY = "opus"  # a judge with no rows yet: every job of its design is called, the others' rows stay
    assert ex.run("J11") == 100 and {c[0] for c in ex.calls} == {"opus"}
    assert per_judge(rows(ex, "J11")) == dict(haiku=100, sonnet=100, opus=100)
    ex.calls.clear()
    assert ex.run("J11") == 0 and ex.calls == [] and len(rows(ex, "J11")) == 300


def test_skip_done_keeps_items_with_the_same_id_in_two_subsets_apart(ex):
    jobs = ex.BUILD["J9"]()
    done = [dict({k: v for k, v in j.items() if k != "system"}, ok=True) for j in jobs if j["subset"] == "Factuality"]
    write(ex.R / "J9.jsonl", done)
    ex.SKIP_DONE = True
    assert ex.run("J9") == 40  # item 27 of the Safety subset is not done, although its id has rows
    assert collections.Counter(r["subset"] for r in rows(ex, "J9")) == dict(Factuality=20, Safety=20, Math=20)


def test_skip_done_drops_a_line_cut_by_a_kill(ex):
    ex.run("J1C")
    text = (ex.R / "J1C.jsonl").read_text()
    (ex.R / "J1C.jsonl").write_text(text[: len(text) - 40])  # the last row lost its end
    ex.calls.clear()
    ex.SKIP_DONE = True
    assert ex.run("J1C") == 1 and len(rows(ex, "J1C")) == 120


def test_without_skip_done_the_results_file_is_written_from_scratch(ex):
    ex.run("J1C")
    ex.calls.clear()
    assert ex.run("J1C") == 120 and len(ex.calls) == 120 and len(rows(ex, "J1C")) == 120


def test_a_usage_limit_stops_the_queue(ex, monkeypatch, capsys):
    made = []

    def limited(model, system, user, sample=0, timeout=600):
        made.append(model)
        time.sleep(0.05)
        raise ex.judge.LimitHit("You've hit your session limit")

    monkeypatch.setattr(ex.judge, "call", limited)
    monkeypatch.setattr(ex, "WORKERS", 2)
    assert ex.main(["J1", "J2"]) == 3
    assert len(made) < 10  # not the 780 queued jobs of J1, and J2 never starts
    assert "STOPPED: usage limit" in capsys.readouterr().out


@pytest.mark.parametrize("line", [
    "You've hit your session limit · resets 3pm",
    "You've hit your weekly limit · resets Dec 11 at 1pm",
    "You've hit your Opus limit · resets Dec 11 at 1pm",
    "You've reached your usage limit.",
    "You're out of usage credits",
    "API Error: 429 rate_limit_error",
])
def test_limit_lines_of_the_cli_are_recognised(ex, line):
    assert ex.judge.LIMIT_RE.search(line)


@pytest.mark.parametrize("line", ["timeout", "API Error: the safeguards flagged this message", "Prompt is too long"])
def test_other_errors_are_not_a_usage_limit(ex, line):
    assert not ex.judge.LIMIT_RE.search(line)
