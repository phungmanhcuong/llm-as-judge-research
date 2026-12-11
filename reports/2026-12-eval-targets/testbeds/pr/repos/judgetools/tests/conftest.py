"""The modules are plain scripts in two folders; the tests import them by name."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for folder in ("verification", "golden"):
    sys.path.insert(0, str(ROOT / "tools" / folder))
