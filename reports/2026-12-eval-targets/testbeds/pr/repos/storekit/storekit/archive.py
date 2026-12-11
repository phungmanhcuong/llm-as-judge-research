"""Unpack uploaded zip files."""

from __future__ import annotations

import os
import zipfile

from storekit.paths import safe_join


def list_members(zip_path: str) -> list[str]:
    """The names of the files in the archive (folders left out), in archive order."""
    with zipfile.ZipFile(zip_path) as z:
        return [info.filename for info in z.infolist() if not info.is_dir()]


def extract_all(zip_path: str, dest: str) -> list[str]:
    """Write every file of the archive under dest and return the paths written. Member names come from whoever
    made the archive: each goes through safe_join, so a name that would land outside dest ('../x', an absolute
    path) is a ValueError, raised before anything is written."""
    with zipfile.ZipFile(zip_path) as z:
        targets = [(info, safe_join(dest, info.filename)) for info in z.infolist() if not info.is_dir()]
        for info, target in targets:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as f:
                f.write(z.read(info))
    return [target for _, target in targets]
