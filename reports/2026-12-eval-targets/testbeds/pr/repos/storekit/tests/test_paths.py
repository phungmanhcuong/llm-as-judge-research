import os

import pytest

from storekit.paths import safe_join, sanitize_filename


def test_safe_join_stays_under_the_root(tmp_path):
    root = str(tmp_path)
    assert safe_join(root, "a", "b.txt") == os.path.join(root, "a", "b.txt")
    assert safe_join(root, "a/../b.txt") == os.path.join(root, "b.txt")
    assert safe_join(root) == root and safe_join(root, ".") == root


@pytest.mark.parametrize("parts", [("..",), ("../x",), ("a", "../../x"), ("/etc/passwd",), ("a", "/etc/passwd")])
def test_safe_join_refuses_to_leave_the_root(tmp_path, parts):
    with pytest.raises(ValueError):
        safe_join(str(tmp_path / "root"), *parts)


def test_sanitize_filename_keeps_the_base_name():
    assert sanitize_filename("report 2024 (final).pdf") == "report_2024_final_.pdf"
    assert sanitize_filename("../../etc/passwd") == "passwd"
    assert sanitize_filename("C:\\Users\\ann\\cv.docx") == "cv.docx"


def test_sanitize_filename_edge_names():
    assert sanitize_filename(".bashrc") == "bashrc" and sanitize_filename("...") == "file"
    assert sanitize_filename("") == "file" and sanitize_filename("///") == "file"
    assert sanitize_filename("x" * 300) == "x" * 100 and sanitize_filename("abcdef", max_len=3) == "abc"
