import pytest

import common


def test_blank_lines_are_counted(tmp_path):
    path = tmp_path / "rows.jsonl"
    path.write_text('{"id": 1}\n\n\n{"id": }\n')
    with pytest.raises(ValueError, match=r"rows\.jsonl:4: not JSON"):
        common.read_jsonl(path)
