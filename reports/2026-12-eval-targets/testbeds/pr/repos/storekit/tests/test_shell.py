import sys

import pytest

from storekit.shell import display, run

ECHO = [sys.executable, "-c", "import sys; print('|'.join(sys.argv[1:]))"]


def test_run_passes_arguments_as_they_are():
    assert run(ECHO + ["a b", "$HOME", "x; echo y"]) == "a b|$HOME|x; echo y\n"


def test_run_raises_on_a_failed_program():
    with pytest.raises(RuntimeError, match="exited with 3"):
        run([sys.executable, "-c", "import sys; sys.exit(3)"])


def test_display_quotes_for_reading():
    assert display(["cp", "my file.txt", "/tmp/x"]) == "cp 'my file.txt' /tmp/x"
