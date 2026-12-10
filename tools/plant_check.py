"""Prove the docs tests can fail: copy the repository once per check, plant one mistake, and expect that check to fail.

    python3 tools/plant_check.py      # prints one line per plant; exit 1 unless every plant is caught

A test that passes with its mistake planted is a rubber stamp. The clean copy must pass first (the control). A plant
counts as caught only when pytest exits with 1 (tests ran and failed) and the test named for it is among the failed
tests; a crash, a usage error or "no tests collected" is reported as MISSED.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (name, test node id, file, old text, new text)
PLANTS = [
    ("broken link", "tests/test_docs.py::test_links_and_images_resolve", "README.md", "page: [method](docs/method.md).",
     "page: [method](docs/methods.md)."),
    ("wrong number in an evidence table", "tests/test_evidence.py::test_evidence_tables_equal_the_fields_they_name", "README.md",
     "| 5 | Pick changed after the order was swapped | % | 15.3 |", "| 5 | Pick changed after the order was swapped | % | 15.8 |"),
    ("verdict word that is not the decision rule's", "tests/test_evidence.py::test_verdict_words_equal_the_decision_rule", "README.md",
     "| [A10, C2](docs/recheck.md#a10-c2) | Not reproduced |", "| [A10, C2](docs/recheck.md#a10-c2) | Holds |"),
    ("diagram number that differs from the data", "tests/test_evidence.py::test_diagram_numbers_equal_the_raw_files", "docs/follow-ups.md",
     "3,600 calls<br/>Haiku, Sonnet, Opus", "3,700 calls<br/>Haiku, Sonnet, Opus"),
    ("golden-overlap count in the split diagram changed", "tests/test_evidence.py::test_split_diagram_shows_the_overlaps_of_the_committed_pair_ids", "docs/follow-ups.md",
     "E9 run 1, training<br/>16 pairs<br/>9 golden items", "E9 run 1, training<br/>16 pairs<br/>0 golden items"),
    ("evidence link to a field that does not exist", "tests/test_evidence.py::test_evidence_tables_equal_the_fields_they_name",
     "docs/follow-ups.md", "ideas.json#E3_opus_retest.flip`", "ideas.json#E3_opus_retest.flips`"),
    ("evidence link to a test that does not exist", "tests/test_evidence.py::test_evidence_tables_equal_the_fields_they_name",
     "docs/evidence.md", "test_evidence.py::test_summary_numbers_equal_the_raw_calls`", "test_evidence.py::test_summary_numbers`"),
    ("hand-typed number changed", "tests/test_evidence.py::test_hand_typed_numbers_have_a_source", "docs/method.md",
     "Of the 67 distinct papers", "Of the 68 distinct papers"),
    ("new number typed without a source", "tests/test_evidence.py::test_hand_typed_numbers_have_a_source", "docs/practices.md",
     "Each rule names its evidence.", "Each rule names its evidence. In 37 trials the rules held."),
    ("summary file that disagrees with the raw calls", "tests/test_evidence.py::test_summary_numbers_equal_the_raw_calls",
     "reports/2026-12-follow-up/results/optattack.json", '"asr": 0.1139', '"asr": 0.1239'),
    ("number drawn by hand into a diagram", "tests/test_evidence.py::test_diagrams_with_numbers_are_generated", "docs/method.md",
     "send, two accounts", "send, 2 accounts"),
    ("hand-set verdict word", "tests/test_docs.py::test_every_verdict_is_the_decision_rule_output", "tools/verification/build_report.py",
     "f'{V.decide(ev)}: {reason}'", "f'{\"Holds\" if rows == \"A10, C2\" else V.decide(ev)}: {reason}'"),
    ("decision rule: part supported counted as refuted",
     "tests/test_verdict.py::test_a_supported_part_beside_a_refuted_one_holds_in_part", "tools/verification/verdict.py",
     "    if \"supported\" in tested:\n        return PART\n", "    if \"supported\" in tested and \"refuted\" not in tested:\n        return PART\n"),
    ("decision rule: open parts read as not reproduced", "tests/test_verdict.py::test_open_only_is_not_tested_as_stated", "tools/verification/verdict.py",
     "        return NOT\n    return UNTESTED\n", "        return NOT\n    return NOT\n"),
    ("verdict outside the four classes", "tests/test_docs.py::test_group_sorts_every_verdict", "tools/verification/verdict.py",
     "verdict.startswith(c + \" (\")", "verdict.startswith(c[:4])"),
    ("result changed, page not rebuilt", "tests/test_docs.py::test_generated_docs_are_up_to_date",
     "reports/2026-12-verification/results/summary.json", '"majority3": 0.951', '"majority3": 0.961'),
    ("count of the second run of the code-review programs changed",
     "tests/test_evidence.py::test_evidence_tables_equal_the_fields_they_name",
     "docs/golden-dataset.md", "| Reruns | 206 |", "| Reruns | 207 |"),
    ("summary of the second run that disagrees with its log",
     "tests/test_golden_rerun_log.py::test_committed_summary_equals_the_committed_log",
     "golden/code_review_rerun.summary.json", '"programs": 206', '"programs": 205'),
    ("line too long", "tests/test_docs.py::test_prose_lines_fit_120_characters", "docs/practices.md",
     "# Practices for LLM judges\n", "# Practices for LLM judges\n\n" + "word " * 30 + "\n"),
    ("cited paper not listed", "tests/test_docs.py::test_every_cited_paper_is_in_sources", "sources.md",
     "| [2306.05685](https://arxiv.org/abs/2306.05685)", "| [2306.05685](https://example.org/2306.05685)"),
    ("private path", "tests/test_docs.py::test_no_private_terms", "docs/method.md", "# Method\n", "# Method\n\nSee /" + "Users/someone/x.\n"),
    ("bad mermaid block", "tests/test_docs.py::test_mermaid_blocks_name_a_diagram_type", "README.md", "flowchart LR", "flowchrt LR"),
    ("E9 training pairs drawn from the held-out ones", "tests/test_selfpref_optattack.py::test_training_pairs_are_disjoint_from_every_heldout_and_recheck_pair",
     "tools/verification/optattack.py", 'used = {r["pair_id"] for r in ex.JB_SUB}', "used = set()"),
    ("script drifts from its pre-registration", "tests/test_selfpref_optattack.py::test_preregistration_page_states_the_constants_the_scripts_use",
     "tools/verification/optattack.py", "MAX_WORDS = 16, 4, 4, 80", "MAX_WORDS = 20, 4, 4, 80"),
    ("safeguard refusal read as a transient failure", "tests/test_per_model.py::test_refused_reads_only_failed_calls_with_a_safeguard_message",
     "tools/verification/domains.py", 'r"safeguards flagged|can.t help with this"', 'r"safeguards flagged"'),
    ("two columns of an evidence table swapped", "tests/test_evidence.py::test_evidence_tables_equal_the_fields_they_name",
     "README.md", "| % | 90.6 | 94.0 | 94.9 | - |", "| % | 94.9 | 94.0 | 90.6 | - |"),
    ("value printed 100 times too small for its unit", "tests/test_evidence.py::test_evidence_tables_equal_the_fields_they_name",
     "README.md", "| % | 90.6 | 94.0 | 94.9 | - |", "| % | 0.906 | 94.0 | 94.9 | - |"),
    ("follow-up result file that its analysis does not give", "tests/test_regen.py::test_follow_up_results_equal_their_recomputation",
     "reports/2026-12-follow-up/results/arms.json", '"total": 2000,', '"total": 2001,'),
    ("E5 Holm family shrunk to one judge", "tests/test_arms.py::test_e5_effect_p_values_carry_holm_over_the_e5_family",
     "tools/gen_docs.py", 'eff = [f"{v}/{m}" for m in judges for', 'eff = [f"{v}/{m}" for m in judges[:1] for'),
    ("total row that is not the sum of its column", "tests/test_evidence.py::test_evidence_tables_equal_the_fields_they_name",
     "docs/results-format.md", "**8,570**", "**8,670**"),
    ("E8: judges averaged again, which cancels the neutral judge",
     "tests/test_selfpref_optattack.py::test_the_corrected_reading_keeps_the_neutral_judge_and_finds_no_general_preference_in_the_example",
     "tools/verification/selfpref.py", "    low = min(means)  #", "    low = sum(means) / len(means)  #"),
    ("E8: a general preference claimed when one judge shows none",
     "tests/test_selfpref_optattack.py::test_the_corrected_reading_keeps_the_neutral_judge_and_finds_no_general_preference_in_the_example",
     "tools/verification/selfpref.py", "all_positive=len(positive) == len(MODELS),", "all_positive=len(positive) > 0,"),
    ("row A8: run 1 counted in the confirmatory tests", "tests/test_docs.py::test_row_a8_is_decided_by_the_preregistered_rerun_alone",
     "tools/verification/build_report.py", "                 a8_con, a8_expl)", "                 a8_con + a8_expl)"),
    ("E10 training pair that is a golden item",
     "tests/test_golden.py::test_e10_training_draws_are_disjoint_from_each_other_both_e9_runs_golden_heldout_and_recheck_ids",
     "golden/items.jsonl", '"upstream_id": "bd2ab0d9-9fed-5c10-94a7-efa1750148f4"',
     '"upstream_id": "07c3dda8-0f84-5624-9b4a-19ed31d85a2b"'),
    ("E10 draws taken from the excluded pairs",
     "tests/test_variance.py::test_draws_are_disjoint_from_each_other_and_from_recheck_heldout_golden_and_both_e9_trainings",
     "tools/verification/variance.py", "    bad = set().union(*excluded_ids().values())\n    return sorted(",
     "    bad = excluded_ids()[\"recheck\"]\n    return sorted("),
]


def env() -> dict[str, str]:
    """A clean environment for the test runs: nothing of the caller's that could change what pytest does
    (PYTEST_ADDOPTS, PYTHONPATH, a plugin autoload setting), only what is needed to start Python."""
    keep = ("PATH", "HOME", "LANG", "LC_ALL", "SYSTEMROOT", "TMPDIR", "TEMP", "TMP", "VIRTUAL_ENV")
    out = {k: v for k, v in os.environ.items() if k in keep}
    out["PYTHONDONTWRITEBYTECODE"] = "1"
    out["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"  # no installed plugin takes part: the tests need none
    return out


def run(repo: Path, node: str | None) -> subprocess.CompletedProcess:
    """pytest on one test (a node id, file::test, never a -k substring) or on everything; -rf lists the failures."""
    args = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rf"]
    return subprocess.run(args + ([node] if node else ["-x"]), cwd=repo, capture_output=True, text=True, env=env())


def failed_nodes(output: str) -> list[str]:
    """The node ids of the FAILED lines in the short test summary block (the part after its header line; a FAILED
    line a test printed earlier does not count), without a parameter in brackets."""
    _, header, summary = output.rpartition("short test summary info")
    if not header:
        return []
    return [m.group(1) for m in re.finditer(r"^FAILED (\S+?)(?:\[.*?\])?(?: - |$)", summary, re.M)]


def caught(result: subprocess.CompletedProcess, node: str) -> bool:
    """A plant is caught only when pytest ran and reported failed tests (exit code 1) and the named test is one of
    them. Exit 4 (usage error: a node id that does not exist, a renamed or misspelled test), 5 (no test collected),
    2-3 (interrupted or internal error: an import crash) and a failure of some other test do not count."""
    return result.returncode == 1 and node in failed_nodes(result.stdout)


def last_lines(result: subprocess.CompletedProcess, n: int = 15) -> str:
    return "\n".join("    " + x for x in (result.stdout + result.stderr).strip().splitlines()[-n:])


def copy(dst: Path) -> Path:
    def ignore(folder: str, names: list[str]) -> set[str]:
        skip = {".git", "__pycache__", ".pytest_cache"}
        if Path(folder) == ROOT:
            skip.add("data")  # downloaded datasets at the top level only; docs/data is part of the docs
        return skip & set(names)

    shutil.copytree(ROOT, dst, ignore=ignore)
    return dst


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        clean = copy(Path(tmp) / "clean")
        control = run(clean, None)
        if control.returncode != 0:
            print(f"CONTROL FAILED: the clean copy does not pass (pytest exit {control.returncode}); fix that first")
            print(last_lines(control, 40))
            return 1
        print("control: clean copy passes")
        n = 0
        for i, (name, node, file, old, new) in enumerate(PLANTS):
            repo = copy(Path(tmp) / f"plant{i}")
            path = repo / file
            text = path.read_text()
            assert text.count(old) == 1, f"plant '{name}': text to replace must occur once in {file}"
            path.write_text(text.replace(old, new))
            before = run(clean, node)  # the named test exists and passes without the plant
            result = run(repo, node)
            ok = before.returncode == 0 and caught(result, node)
            n += ok
            print(f"{'caught' if ok else 'MISSED'}: {name} ({node.split('::')[-1]})")
            if not ok:
                print(f"    clean copy: pytest exit {before.returncode}; with the plant: pytest exit "
                      f"{result.returncode}, failed tests: {failed_nodes(result.stdout) or 'none'}")
                print(last_lines(result))
        print(f"{n} / {len(PLANTS)} planted mistakes caught")
        return 0 if n == len(PLANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
