from __future__ import annotations

import hashlib
import json
import re


def _flatten(obj: dict, prefix: str = "") -> dict[str, object]:
    out: dict[str, object] = {}
    for k, v in obj.items():
        key = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            out.update(_flatten(v, key))
        else:
            out[key] = v
    return out


def diff_configs(baseline: dict, run: dict) -> list[tuple[str, object, object]]:
    """Return sorted `(key_path, baseline_value, run_value)` differences between nested dicts."""
    b_flat = _flatten(baseline)
    r_flat = _flatten(run)
    diffs: list[tuple[str, object, object]] = []
    for k in sorted(set(b_flat.keys()) | set(r_flat.keys())):
        if b_flat.get(k) != r_flat.get(k):
            diffs.append((k, b_flat.get(k), r_flat.get(k)))
    return diffs


def _slug(val: object) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "", str(val))
    return s[:16] if s else "none"


def generate_run_name(baseline: dict, run: dict, prefix: str = "Base") -> str:
    """Generate a concise run name from config differences against `baseline`."""
    diffs = diff_configs(baseline, run)
    clean_prefix = re.sub(r"[^A-Za-z0-9_-]+", "", prefix) or "Base"
    if not diffs:
        return f"{clean_prefix}-baseline"
    tokens: list[str] = []
    for key, _, new_val in diffs[:4]:
        leaf = key.split(".")[-1]
        tokens.append(f"{_slug(leaf)}{_slug(new_val)}")
    if len(diffs) > 4:
        digest = hashlib.sha256(
            json.dumps(diffs, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()[:6]
        tokens.append(f"plus{len(diffs) - 4}_{digest}")
    return f"{clean_prefix}-" + "-".join(tokens)
