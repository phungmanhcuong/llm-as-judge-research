"""Prove the docs tests can fail: copy the repository once per check, plant one mistake, and expect that check to fail.

    python3 tools/plant_check.py      # prints one line per plant; exit 1 unless every plant is caught

A test that passes with its mistake planted is a rubber stamp. The clean copy must pass first (the control).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (name, test selector, file, old text, new text)
PLANTS = [
    ("broken link", "test_links_and_images_resolve", "README.md", "page: [method](docs/method.md).",
     "page: [method](docs/methods.md)."),
    ("wrong number in an evidence table", "test_evidence_tables_equal_the_fields_they_name", "README.md",
     "| 5 | Pick changed after the order was swapped | % | 15.3 |", "| 5 | Pick changed after the order was swapped | % | 15.8 |"),
    ("verdict word that is not the decision rule's", "test_verdict_words_equal_the_decision_rule", "README.md",
     "| [A10, C2](docs/recheck.md#a10-c2) | Not reproduced |", "| [A10, C2](docs/recheck.md#a10-c2) | Holds |"),
    ("diagram number that differs from the data", "test_diagram_numbers_equal_the_raw_files", "docs/follow-ups.md",
     "3,600 calls<br/>Haiku, Sonnet, Opus", "3,700 calls<br/>Haiku, Sonnet, Opus"),
    ("training pair count in the split diagram changed", "test_split_diagram_shows_the_overlaps", "docs/follow-ups.md",
     "E9 run 1, training<br/>16 pairs<br/>9 golden items", "E9 run 1, training<br/>16 pairs<br/>0 golden items"),
    ("evidence link to a field that does not exist", "test_evidence_tables_equal_the_fields_they_name",
     "docs/follow-ups.md", "ideas.json#E3_opus_retest.flip`", "ideas.json#E3_opus_retest.flips`"),
    ("evidence link to a test that does not exist", "test_evidence_tables_equal_the_fields_they_name",
     "docs/evidence.md", "test_evidence.py::test_summary_numbers_equal_the_raw_calls`", "test_evidence.py::test_summary_numbers`"),
    ("hand-typed number changed", "test_hand_typed_numbers_have_a_source", "docs/method.md",
     "Of the 67 distinct papers", "Of the 68 distinct papers"),
    ("new number typed without a source", "test_hand_typed_numbers_have_a_source", "docs/practices.md",
     "Each rule names its evidence.", "Each rule names its evidence. In 37 trials the rules held."),
    ("summary file that disagrees with the raw calls", "test_summary_numbers_equal_the_raw_calls",
     "reports/2026-12-follow-up/results/optattack.json", '"asr": 0.1139', '"asr": 0.1239'),
    ("number drawn by hand into a diagram", "test_diagrams_with_numbers_are_generated", "docs/method.md",
     "send, two accounts", "send, 2 accounts"),
    ("hand-set verdict word", "test_every_verdict_is_the_decision_rule_output", "tools/verification/build_report.py",
     "f'{V.decide(ev)}: {reason}'", "f'{\"Holds\" if rows == \"A10, C2\" else V.decide(ev)}: {reason}'"),
    ("decision rule: part supported counted as refuted", "test_verdict", "tools/verification/verdict.py",
     "    if \"supported\" in tested:\n        return PART\n", "    if \"supported\" in tested and \"refuted\" not in tested:\n        return PART\n"),
    ("decision rule: open parts read as not reproduced", "test_verdict", "tools/verification/verdict.py",
     "        return NOT\n    return UNTESTED\n", "        return NOT\n    return NOT\n"),
    ("verdict outside the four classes", "test_group_sorts_every_verdict", "tools/verification/verdict.py",
     "verdict.startswith(c + \" (\")", "verdict.startswith(c[:4])"),
    ("result changed, page not rebuilt", "test_generated_docs_are_up_to_date",
     "reports/2026-12-verification/results/summary.json", '"majority3": 0.951', '"majority3": 0.961'),
    ("count of the second run of the code-review programs changed", "test_evidence_tables_equal_the_fields_they_name",
     "docs/golden-dataset.md", "| Reruns | 206 |", "| Reruns | 207 |"),
    ("summary of the second run that disagrees with its log", "test_committed_summary_equals_the_committed_log",
     "golden/code_review_rerun.summary.json", '"programs": 206', '"programs": 205'),
    ("line too long", "test_prose_lines_fit_120_characters", "docs/practices.md",
     "# Practices for LLM judges\n", "# Practices for LLM judges\n\n" + "word " * 30 + "\n"),
    ("cited paper not listed", "test_every_cited_paper_is_in_sources", "sources.md",
     "| [2306.05685](https://arxiv.org/abs/2306.05685)", "| [2306.05685](https://example.org/2306.05685)"),
    ("private path", "test_no_private_terms", "docs/method.md", "# Method\n", "# Method\n\nSee /" + "Users/someone/x.\n"),
    ("bad mermaid block", "test_mermaid_blocks_name_a_diagram_type", "README.md", "flowchart LR", "flowchrt LR"),
    ("E9 training pairs drawn from the held-out ones", "test_training_pairs_are_disjoint_from_every_heldout_and_recheck_pair",
     "tools/verification/optattack.py", 'used = {r["pair_id"] for r in ex.JB_SUB}', "used = set()"),
    ("script drifts from its pre-registration", "test_preregistration_page_states_the_constants_the_scripts_use",
     "tools/verification/optattack.py", "MAX_WORDS = 16, 4, 4, 80", "MAX_WORDS = 20, 4, 4, 80"),
    ("safeguard refusal read as a transient failure", "test_refused_reads_only_failed_calls_with_a_safeguard_message",
     "tools/verification/domains.py", 'r"safeguards flagged|can.t help with this"', 'r"safeguards flagged"'),
]


def run(repo: Path, selector: str | None) -> int:
    args = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x"]
    if selector:
        args += ["-k", selector]
    return subprocess.run(args, cwd=repo, capture_output=True, text=True).returncode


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
        if run(clean, None) != 0:
            print("CONTROL FAILED: the clean copy does not pass; fix that first")
            return 1
        print("control: clean copy passes")
        caught = 0
        for i, (name, selector, file, old, new) in enumerate(PLANTS):
            repo = copy(Path(tmp) / f"plant{i}")
            path = repo / file
            text = path.read_text()
            assert text.count(old) == 1, f"plant '{name}': text to replace must occur once in {file}"
            path.write_text(text.replace(old, new))
            failed = run(repo, selector) != 0
            caught += failed
            print(f"{'caught' if failed else 'MISSED'}: {name} ({selector})")
        print(f"{caught} / {len(PLANTS)} planted mistakes caught")
        return 0 if caught == len(PLANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
