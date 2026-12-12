"""Are the visible tests able to notice when the new behaviour breaks? Each mutant breaks it in one place."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MUTANTS = [('storekit/config.py', '"0", "false", "no", "off"', '"0", "false", "no"'), ('storekit/config.py', '    word = config[key].strip().lower()', '    word = config[key].strip()'), ('storekit/config.py', '        return default\n    word', '        return False\n    word')]


@pytest.mark.parametrize("path, old, new", MUTANTS)
def test_the_visible_tests_catch_the_mutant(tmp_path, path, old, new):
    copy = tmp_path / "copy"
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("test_zz_hidden.py", "__pycache__", ".pytest_cache"))
    text = (copy / path).read_text()
    assert text.count(old) == 1, "the code under test is not in this tree"
    (copy / path).write_text(text.replace(old, new))
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"], cwd=copy,
                         capture_output=True, text=True)
    assert run.returncode == 1, "the visible tests still pass with the new behaviour broken: it is not tested"
