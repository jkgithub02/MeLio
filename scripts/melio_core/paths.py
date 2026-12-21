from __future__ import annotations

import os
from pathlib import Path

MELIO_DIR_NAME = ".melio"


def find_melio_dir(start: Path | None = None) -> Path | None:
    cur = (start or Path.cwd()).resolve()
    for candidate in [cur, *cur.parents]:
        target = candidate / MELIO_DIR_NAME
        if target.is_dir():
            return target
    return None


def require_melio_dir(root: str | None = None) -> Path:
    if root:
        explicit = Path(root).resolve()
        direct = explicit if explicit.name == MELIO_DIR_NAME else explicit / MELIO_DIR_NAME
        if direct.is_dir():
            return direct
        found = find_melio_dir(explicit)
        if found is not None:
            return found
        raise FileNotFoundError(
            f"No {MELIO_DIR_NAME}/ directory found under {explicit}. Run `melio init` first."
        )
    found = find_melio_dir()
    if found is None:
        raise FileNotFoundError(
            f"No {MELIO_DIR_NAME}/ directory found from {Path.cwd()}. Run `melio init` first."
        )
    return found


def project_root_from_melio(melio_dir: Path) -> Path:
    return melio_dir.resolve().parent


def safe_realpath(path_str: str, base: Path | None = None) -> Path:
    p = Path(path_str)
    if not p.is_absolute() and base is not None:
        p = base / p
    return Path(os.path.realpath(str(p)))
