import os
import zipfile

import pytest

from storekit.archive import extract_all, list_members


def make_zip(path, members: dict) -> str:
    with zipfile.ZipFile(path, "w") as z:
        for name, data in members.items():
            z.writestr(name, data)
    return str(path)


def test_extract_all_writes_the_files(tmp_path):
    archive = make_zip(tmp_path / "a.zip", {"readme.txt": "hi", "docs/guide.txt": "guide"})
    dest = str(tmp_path / "out")
    written = extract_all(archive, dest)
    assert sorted(os.path.relpath(p, dest) for p in written) == [os.path.join("docs", "guide.txt"), "readme.txt"]
    assert open(os.path.join(dest, "docs", "guide.txt")).read() == "guide"
    assert list_members(archive) == ["readme.txt", "docs/guide.txt"]


@pytest.mark.parametrize("name", ["../evil.txt", "docs/../../evil.txt", "/tmp/evil.txt"])
def test_extract_all_refuses_names_that_leave_the_folder(tmp_path, name):
    archive = make_zip(tmp_path / "a.zip", {"ok.txt": "fine", name: "bad"})
    dest = tmp_path / "out"
    with pytest.raises(ValueError):
        extract_all(archive, str(dest))
    assert not (dest / "ok.txt").exists()  # nothing was written
    assert not (tmp_path / "evil.txt").exists()
