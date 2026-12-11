import pytest

import compare

ITEMS = [dict(id="q1", format="pointwise", category="math")]
ROW = dict(id="q1", ok=True, mismatch=False, parsed=True, correct=True, verdict="A")


@pytest.mark.parametrize("name", ["../escape", "sub/dir", ".hidden", ""])
def test_a_judge_name_that_is_not_a_plain_file_name_is_refused(tmp_path, name):
    s = compare.compare(ITEMS, {name: {"q1": [ROW]}})
    with pytest.raises(ValueError):
        compare.write_split(s, tmp_path / "split")
    assert not (tmp_path / "escape.json").exists()
