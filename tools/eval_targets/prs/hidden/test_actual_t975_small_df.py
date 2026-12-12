import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools" / "verification"))
import domains  # noqa: E402


def test_t975_has_the_small_sample_values():
    assert [domains.t975(df) for df in (2, 3, 4, 5, 7)] == [4.303, 3.182, 2.776, 2.571, 2.571]
