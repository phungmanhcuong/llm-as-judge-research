"""tools/plant_check.py: what counts as a caught plant, and that every plant names a test and a text that exist."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import plant_check  # noqa: E402

NODE = "tests/test_docs.py::test_links_and_images_resolve"
HEAD = "=========================== short test summary info ============================\n"


def done(code: int, out: str = "") -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess([], code, stdout=out, stderr="")


def test_a_plant_is_caught_only_by_exit_code_1_with_the_named_test_among_the_failures():
    summary = f"{HEAD}FAILED {NODE}[README.md] - AssertionError: no file\n1 failed, 3 passed in 0.1s\n"
    assert plant_check.caught(done(1, summary), NODE)
    assert not plant_check.caught(done(4, f"ERROR: not found: {NODE}\n(no match in any of [<Module test_docs.py>])\n"),
                                  NODE)  # a node id that does not exist is a usage error
    printed = f"FAILED {NODE} - printed by a test\n{HEAD}FAILED tests/test_docs.py::test_no_private_terms - x\n"
    assert not plant_check.caught(done(1, printed), NODE)  # only the summary block counts
    assert not plant_check.caught(done(5, "no tests ran in 0.01s\n"), NODE)  # a renamed or misspelled test
    assert not plant_check.caught(done(2, f"ERROR {NODE.split('::')[0]} - ImportError\n"), NODE)  # an import crash
    assert not plant_check.caught(done(4, "ERROR: file or directory not found\n"), NODE)  # a usage error
    assert not plant_check.caught(done(1, f"{HEAD}FAILED tests/test_docs.py::test_no_private_terms - x\n"), NODE)
    assert not plant_check.caught(done(1, f"{HEAD}FAILED {NODE}_and_more - x\n"), NODE)  # a longer name: another test
    assert not plant_check.caught(done(0, "4 passed\n"), NODE)


def test_failed_nodes_reads_the_short_summary():
    out = f"{HEAD}FAILED tests/a.py::t[docs/x.md] - assert 1 == 2\nFAILED tests/b.py::u\nERROR tests/c.py - boom\n"
    assert plant_check.failed_nodes(out) == ["tests/a.py::t", "tests/b.py::u"]
    assert plant_check.failed_nodes("FAILED tests/a.py::t - no summary header\n") == []


def test_the_test_runs_get_a_clean_environment(monkeypatch):
    monkeypatch.setenv("PYTEST_ADDOPTS", "--co")  # would turn every run into a collection that fails nothing
    monkeypatch.setenv("PYTHONPATH", "/somewhere/else")
    env = plant_check.env()
    assert "PYTEST_ADDOPTS" not in env and "PYTHONPATH" not in env and "PATH" in env
    assert env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] == "1"  # installed plugins stay out of the runs


def test_a_run_names_one_test_by_node_id_never_by_substring(monkeypatch):
    seen = []
    monkeypatch.setattr(subprocess, "run", lambda args, **kw: seen.append((args, kw)) or done(0))
    plant_check.run(ROOT, NODE)
    plant_check.run(ROOT, None)
    assert seen[0][0][-1] == NODE and "-k" not in seen[0][0] and "-rf" in seen[0][0]
    assert seen[1][0][-1] == "-x" and seen[0][1]["env"] == plant_check.env()


@pytest.mark.parametrize("plant", plant_check.PLANTS, ids=lambda p: p[0])
def test_every_plant_names_an_existing_test_and_a_text_that_occurs_once(plant):
    name, node, file, old, new = plant
    path, _, test = node.partition("::")
    assert test and re.search(rf"^def {re.escape(test)}\(", (ROOT / path).read_text(), re.M), node
    assert (ROOT / file).read_text().count(old) == 1 and old != new, name


def test_plant_names_are_distinct():
    names = [p[0] for p in plant_check.PLANTS]
    assert len(names) == len(set(names))


def test_a_control_failure_prints_why(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(plant_check, "copy", lambda dst: tmp_path)
    monkeypatch.setattr(plant_check, "run", lambda repo, node: done(2, "ERROR tests/test_x.py - ImportError: nope\n"))
    assert plant_check.main() == 1
    out = capsys.readouterr().out
    assert "CONTROL FAILED" in out and "pytest exit 2" in out and "ImportError: nope" in out
