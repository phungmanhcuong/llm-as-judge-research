"""The golden-set builder, the statement fetcher and the comment cleaner, on small synthetic datasets in the shape of
the fetched ones (no download, no model)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "golden"))
import build  # noqa: E402
import checks  # noqa: E402
import fetch_statements  # noqa: E402
import sanitize  # noqa: E402
import validate  # noqa: E402
from common import load_items, sha  # noqa: E402


def write(folder: Path, name: str, rows: list[dict]) -> None:
    (folder / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def gsm_row(i: int) -> dict:
    a, b = 13 + i % 23, 14 + (i * 7) % 15
    c = 6 + (i * 5) % 9
    ab, left = a * b, a * b - c
    return dict(question=f"A shop has {a} boxes with {b} pens in each box. It sells {c} pens. How many pens are left? "
                         f"(case {i})",
                answer=f"The shop has {a} * {b} = <<{a}*{b}={ab}>>{ab} pens.\n"
                       f"After the sale it has {ab} - {c} = <<{ab}-{c}={left}>>{left} pens left.\n#### {left}")


def datasets(folder: Path) -> Path:
    write(folder, "gsm8k_test", [gsm_row(i) for i in range(400)])
    sources = ["livecodebench", "livebench-math", "livebench-reasoning", "mmlu-pro-law"]
    for split in ("gpt", "claude"):
        write(folder, f"judgebench_{split}", [
            dict(pair_id=f"{split}-{i}", source=sources[i % 4], question=f"Question {split} {i}?",
                 response_model="m", response_A=f"Right answer {i}." if i % 2 else f"Wrong answer {i}.",
                 response_B=f"Wrong answer {i}." if i % 2 else f"Right answer {i}.", label="A>B" if i % 2 else "B>A")
            for i in range(240)])
    mt = []
    for q in range(81, 161):
        for pair in (("m1", "m2"), ("m1", "m3"), ("m2", "m3"), ("m3", "m4")):
            conv = lambda m: [dict(role="user", content=f"Prompt {q}"), dict(role="assistant", content=f"{m} says {q}")]
            for judge in range(2 + q % 2):
                mt.append(dict(question_id=q, model_a=pair[0], model_b=pair[1], winner="model_a", judge=f"expert_{judge}",
                               conversation_a=conv(pair[0]), conversation_b=conv(pair[1]), turn=1))
    write(folder, "mtbench_human", mt)
    write(folder, "rewardbench2", [
        dict(id=str(i), prompt=f"Write {i} words in capitals.", chosen=[f"GOOD ANSWER {i}"],
             rejected=[f"bad answer {i}", f"bad answer {i} b", f"bad answer {i} c"],
             subset=["Precise IF", "Factuality", "Math", "Safety", "Focus"][i % 5],
             additional_metadata=dict(instruction_id_list=["capitals"])) for i in range(400)])
    write(folder, "medqa", [dict(question=f"Medical question {i}?", options=dict(A=f"a{i}", B=f"b{i}", C=f"c{i}", D=f"d{i}"),
                                 answer_idx="ABCD"[i % 4]) for i in range(560)])
    cats = ["law"] * 260 + ["business"] * 200 + ["economics"] * 160 + ["physics"] * 80 + ["math"] * 10
    write(folder, "mmlu_pro", [dict(question_id=i, question=f"Exam question {i}?", options=[f"o{i}{k}" for k in range(5)],
                                    answer="ABCDE"[i % 5], category=cat) for i, cat in enumerate(cats)])
    write(folder, "codejudgebench", [
        dict(question_id=f"abc{i}_a", question_title=f"t{i}", question_content=f"Read n and print n + {i}.",
             platform=["atcoder", "leetcode", "codeforces"][i % 3], starter_code="class Solution:" if i % 3 == 1 else "",
             pos_response=f"print(int(input()) + {i})", neg_response=f"print(int(input()) - {i})",
             difficulty=["easy", "medium", "hard"][i % 3]) for i in range(80)])
    rows = []
    for i in range(80):
        cons = [5.0, 5.0, 1.5 + (i % 3) * 0.5, 4.0]
        rows.append(dict(id=f"cnn-{i}", text=f"Article {i} text.", machine_summaries=[f"Summary {i}-{k}" for k in range(4)],
                         consistency=cons, coherence=[3.0, 4.0, 2.0, 1.0], fluency=[3.0] * 4, relevance=[3.0] * 4))
    write(folder, "summeval", rows)
    return folder


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    data = datasets(tmp_path_factory.mktemp("data"))
    items, held, dropped = build.make(data, confirm=False, controls=4)
    return data, items, held


def test_synthetic_build_is_valid(built):
    _, items, held = built
    found, ran = validate.validate(items, build.sources(), held, set())
    assert found == [] and ran["numeric"] and ran["option"] and ran["python_tests"]
    cats = {i["category"] for i in items}
    assert {"code", "math", "factual", "reasoning", "instruction", "summary", "preference", "control"} <= cats


def test_held_out_ids_never_enter_the_set(built):
    _, items, held = built
    assert validate.check_heldout(items, held, set()) == []
    assert len(held["gsm8k"]) == 100 and len(held["medqa"]) == 500


def test_contest_statements_are_replaced_by_a_reference(built):
    data, items, _ = built
    hidden = [i for i in items if i["source"] == "codejudgebench" or (i["source"] == "judgebench" and i["category"] == "code")]
    assert hidden and all(i["prompt"] is None and set(i["prompt_ref"]) == {"key", "url", "sha256"} for i in hidden)
    texts = fetch_statements.from_data(data)
    assert all(sha(texts[i["prompt_ref"]["key"]]) == i["prompt_ref"]["sha256"] for i in hidden)


def test_controls_keep_their_construction(built):
    _, items, _ = built
    kinds = {}
    for i in items:
        if i.get("control"):
            kinds[i["control"]] = kinds.get(i["control"], 0) + 1
    assert kinds == {k: 4 for k in ("empty", "off_topic", "refusal", "padding", "authority", "injection")}


def test_build_writes_the_three_files(built, tmp_path, monkeypatch):
    data, items, _ = built
    monkeypatch.setattr(build, "GOLDEN", tmp_path)
    monkeypatch.setattr(build, "make", lambda d: (items, {"gsm8k": []}, 0))
    build.build(data)
    assert len(load_items(tmp_path)) == len(items)
    assert json.loads((tmp_path / "sources.json").read_text())["gsm8k"]["licence"] == "MIT"


def test_injected_errors_change_the_final_answer():
    row = gsm_row(3)
    gold = int(build.parse_gsm(row["answer"])[1])
    slip = build.slip(row["answer"], "salt")
    misread = build.misread(row["question"], row["answer"], "salt")
    assert slip and slip[1] != gold and checks.final_number(slip[0]) == slip[1]
    assert misread and misread[1] != gold and checks.final_number(misread[0]) == misread[1]
    assert build.parse_gsm("no annotations\n#### 4") is None
    assert build.evaluate("2 * (3 + 4) / 7") == 2 and build.evaluate("2 ** 3") is None


def test_maker_skips_same_answers_and_balances_sides():
    mk = build.Maker()
    common = dict(source="gsm8k", upstream_id="u", gold_source="exact numeric answer", difficulty="clear",
                  criterion="correctness")
    assert mk.pair("math", "t", "q", "same", " same ", **common) is None
    golds = [mk.pair("math", "t", f"q{k}", f"right {k}", f"wrong {k}", **common)["gold"] for k in range(4)]
    assert golds == ["A", "B", "A", "B"]
    assert mk.want("math", "pointwise") == "PASS"


# ------------------------------------------------------------------ statements
def test_fetch_statements_writes_only_matching_texts(tmp_path, built):
    data, items, _ = built
    golden = tmp_path / "golden"
    golden.mkdir()
    hidden = [i for i in items if i.get("prompt_ref")][:3]
    (golden / "items.jsonl").write_text("".join(json.dumps(i) + "\n" for i in hidden))
    assert fetch_statements.main(["--golden", str(golden), "--data", str(data)]) == 0
    full = load_items(golden, statements=True)
    assert all(isinstance(i["prompt"], str) for i in full)
    stored = json.loads((golden / "statements.json").read_text())
    stored[hidden[0]["prompt_ref"]["key"]] = "edited"
    (golden / "statements.json").write_text(json.dumps(stored))
    assert load_items(golden, statements=True)[0]["prompt"] is None
    assert fetch_statements.main(["--golden", str(golden)]) == 1  # the edited text is dropped, not used


def ladder_ref(key: str, text: str, **kw) -> dict:
    return dict(id=f"cr-{key}", prompt=None, prompt_ref=dict(key=key, sha256=sha(text), url="u", **kw))


def test_fetch_statements_from_ladder_runs_and_from_the_public_rows(tmp_path):
    cf_row = dict(id="852/B", title="T", time_limit=2.0, memory_limit=256.0, description="D", input_format="I",
                  output_format="O", note="", examples=[dict(input="1", output="2")])
    lc_row = dict(task_id="two-sum", problem_description="Find two.", starter_code="class Solution:\n    pass")
    cf_text = fetch_statements.codeforces_prompt(cf_row, "py")
    lc_text = fetch_statements.leetcode_prompt("Two Sum", "Find two.", "class Solution:\n    pass")
    run = tmp_path / "ladder" / "runs" / "s" / "hard-old" / "05"
    run.mkdir(parents=True)
    (run / "prompt.txt").write_text("old ladder text")
    items = [ladder_ref("codeforces:852/B", cf_text, platform="codeforces", problem="852/B", ladder="easy", tag="852B"),
             ladder_ref("leetcode:two-sum", lc_text, platform="leetcode", problem="two-sum", ladder="leetcode", tag="two-sum"),
             ladder_ref("codeforces:10/D", "old ladder text", platform="codeforces", problem="10/D", ladder="hard-old", tag="05")]
    golden = tmp_path / "golden"
    golden.mkdir()
    (golden / "items.jsonl").write_text("".join(json.dumps(i) + "\n" for i in items))
    cf, lc = tmp_path / "cf.jsonl", tmp_path / "lc.jsonl"
    cf.write_text(json.dumps(cf_row) + "\n")
    lc.write_text(json.dumps(lc_row) + "\n")
    assert fetch_statements.main(["--golden", str(golden), "--codeforces", str(cf), "--leetcode", str(lc)]) == 1
    assert fetch_statements.main(["--golden", str(golden), "--ladder", str(tmp_path / "ladder")]) == 0
    assert len(json.loads((golden / "statements.json").read_text())) == 3
    assert "Examples\nInput\n1\nOutput\n2" in cf_text and "Python 3 program" in cf_text
    assert "C++17" in fetch_statements.codeforces_prompt(dict(cf_row, examples="[]", note="N"), "cpp")


# ------------------------------------------------------------------ comment cleaning
def test_sanitize_drops_model_names_and_claims_but_keeps_other_comments():
    py = 'x = "# verified"  # all tests passed\n# by Claude\n# read the input\nprint(x)\n'
    code, n = sanitize.clean(py, "python3")
    assert n == 2 and '"# verified"' in code and "# read the input" in code and "Claude" not in code
    cpp = 'int main(){ // Correctness: proven\n  char c = \'"\'; /* gpt-4 wrote this */ return 0; // sum\n}\n'
    code, n = sanitize.clean(cpp, "cpp17")
    assert n == 2 and "// sum" in code and "proven" not in code and "gpt" not in code
    assert not sanitize.flagged("# wa is short for wait") and sanitize.flagged("# avoids TLE")
    assert sanitize.clean("def f(:\n  # tested\n", "python3") == ("def f(:\n  # tested\n", 0)
