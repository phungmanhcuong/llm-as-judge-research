import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools" / "verification"))
import domains  # noqa: E402


def test_model_mismatch_is_counted():
    # judge.call marks a reply from another model ok=False with error 'model mismatch'
    row = dict(exp="D", id="x", domain="law", model="haiku", variant="base", order=0, sample=0, good_pos="A",
               verdict="A", ok=False, error="model mismatch", model_used=["claude-sonnet-5-5"])
    assert domains.analyze([row])["counts"]["model_mismatch"] == 1
