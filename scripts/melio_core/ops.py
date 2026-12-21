from __future__ import annotations

import os
import re
import shutil
from datetime import datetime
from pathlib import Path

ISO_PREFIX_RE = re.compile(r"(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:?\d{2}|Z)?)")


def compute_eta(log_path: Path, done_regex: str, total: int, window: int = 10) -> dict:
    """Compute measured throughput ETA from ISO-timestamped progress log lines."""
    if not log_path.is_file():
        raise FileNotFoundError(f"Log file not found: {log_path}")
    if window < 2:
        raise ValueError("Window must be at least 2 points.")
    prog_re = re.compile(done_regex)
    points: list[tuple[datetime, int]] = []
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        m_ts = ISO_PREFIX_RE.search(line)
        m_done = prog_re.search(line)
        if m_ts and m_done:
            ts_str = m_ts.group(1).replace("Z", "+00:00")
            try:
                dt = datetime.fromisoformat(ts_str)
                done = int(m_done.group(1))
                points.append((dt, done))
            except ValueError:
                continue
    if len(points) < 2:
        raise ValueError("Need at least 2 timestamped progress lines matching --done-regex to compute ETA.")
    sample = points[-window:]
    dt_min = (sample[-1][0] - sample[0][0]).total_seconds() / 60.0
    delta_done = sample[-1][1] - sample[0][1]
    if dt_min <= 0 or delta_done <= 0:
        raise ValueError("Non-positive progress or elapsed time in measured window.")
    rate = delta_done / dt_min
    remaining = max(0, total - sample[-1][1])
    eta_min = remaining / rate
    return {
        "done": sample[-1][1],
        "total": total,
        "remaining": remaining,
        "rate_per_min": round(rate, 4),
        "eta_minutes": round(eta_min, 2),
        "window_points": len(sample),
        "assumption": f"Constant throughput measured over last {len(sample)} points ({dt_min:.2f} min).",
    }


def inspect_storage(paths: list[str], base: Path) -> list[dict]:
    """Inspect realpath, symlink status, existence, and disk usage for target paths."""
    results: list[dict] = []
    for raw in paths:
        p = Path(raw)
        if not p.is_absolute():
            p = base / p
        is_symlink = p.is_symlink()
        real = Path(os.path.realpath(str(p)))
        exists = real.exists()
        target_for_usage = real if exists else real.parent
        free_gb = total_gb = 0.0
        if target_for_usage.exists():
            usage = shutil.disk_usage(str(target_for_usage))
            free_gb = round(usage.free / (1024**3), 2)
            total_gb = round(usage.total / (1024**3), 2)
        results.append(
            {
                "input": raw,
                "is_symlink": is_symlink,
                "realpath": str(real),
                "exists": exists,
                "broken_symlink": is_symlink and not exists,
                "free_gb": free_gb,
                "total_gb": total_gb,
            }
        )
    return results
