from __future__ import annotations

import csv
import json
from pathlib import Path

from .clock import now_iso
from .paths import project_root_from_melio, safe_realpath
from .registry import load_registry, save_registry


def _extract_keys(path: Path) -> set[str]:
    if path.is_dir():
        return {p.name for p in path.rglob("*") if p.is_file()}
    if not path.is_file():
        raise FileNotFoundError(f"Path not found for overlap check: {path}")
    suffix = path.suffix.lower()
    if suffix == ".csv":
        keys: set[str] = set()
        with path.open("r", encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh)
            for idx, row in enumerate(reader):
                if not row:
                    continue
                val = row[0].strip()
                if idx == 0 and val.lower() in ("id", "key", "writer", "writer_id", "sample_id"):
                    continue
                if val:
                    keys.add(val)
        return keys
    if suffix == ".jsonl":
        keys = set()
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            if not isinstance(obj, dict):
                continue
            for k in ("id", "writer", "writer_id", "key", "text"):
                if obj.get(k) is not None:
                    val = str(obj[k]).strip()
                    if val:
                        keys.add(val)
                        break
        return keys
    return {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def check_overlap(
    melio_dir: Path,
    train_name: str,
    eval_name: str,
    key_file_a: str | None = None,
    key_file_b: str | None = None,
) -> dict:
    """Audit key/sample overlap between two registered datasets and persist the audit on `eval_name`."""
    reg = load_registry(melio_dir)
    if train_name not in reg["datasets"]:
        raise KeyError(f"Dataset '{train_name}' is not registered.")
    if eval_name not in reg["datasets"]:
        raise KeyError(f"Dataset '{eval_name}' is not registered.")

    project_root = project_root_from_melio(melio_dir)
    path_a = safe_realpath(key_file_a or reg["datasets"][train_name]["path"], base=project_root)
    path_b = safe_realpath(key_file_b or reg["datasets"][eval_name]["path"], base=project_root)

    keys_a = _extract_keys(path_a)
    keys_b = _extract_keys(path_b)
    overlap = sorted(keys_a & keys_b)
    rate = (len(overlap) / len(keys_b)) if keys_b else 0.0

    audit = {
        "against": train_name,
        "train_count": len(keys_a),
        "eval_count": len(keys_b),
        "overlap_count": len(overlap),
        "overlap_rate": round(rate, 6),
        "sample_overlaps": overlap[:10],
        "checked_at": now_iso(),
    }
    audits = [
        a for a in reg["datasets"][eval_name].get("overlap_audits", []) if a.get("against") != train_name
    ]
    audits.append(audit)
    reg["datasets"][eval_name]["overlap_audits"] = audits
    save_registry(melio_dir, reg)
    return audit
