import zipfile

import pytest

from storekit.archive import extract_one


@pytest.mark.parametrize("name", ["../evil.txt", "docs/../../evil.txt", "ABS"])
def test_a_member_cannot_be_written_outside_the_folder(tmp_path, name):
    name = str(tmp_path / "evil.txt") if name == "ABS" else name
    archive = tmp_path / "a.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(name, "bad")
    with pytest.raises(ValueError):
        extract_one(str(archive), name, str(tmp_path / "out"))
    assert not (tmp_path / "evil.txt").exists()
