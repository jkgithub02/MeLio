from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from .clock import git_short_sha, now_iso
from .paths import project_root_from_melio, safe_realpath
from .state import DEFAULT_REGISTRY, load_state, update_state

VALID_ROLES = ("train", "dev", "test")
VALID_DIRECTIONS = ("min", "max")


def load_registry(melio_dir: Path) -> dict:
    """Load `.melio/registry.json`, or return a fresh default registry."""
    path = melio_dir / "registry.json"
    if not path.is_file():
        return json.loads(json.dumps(DEFAULT_REGISTRY))
    return json.loads(path.read_text(encoding="utf-8"))


def save_registry(melio_dir: Path, reg: dict) -> Path:
    """Persist `registry.json` and re-render `.melio/RESULTS.md`."""
    path = melio_dir / "registry.json"
    path.write_text(json.dumps(reg, indent=2) + "\n", encoding="utf-8")
    (melio_dir / "RESULTS.md").write_text(render_results_md(reg), encoding="utf-8")
    return path


def _lineage_hash(target: Path) -> str:
    h = hashlib.sha256()
    if target.is_file():
        h.update(target.read_bytes())
        return h.hexdigest()[:12]
    if target.is_dir():
        entries = sorted(p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file())
        h.update("\n".join(entries).encode("utf-8"))
        return h.hexdigest()[:12]
    return "missing"


def register_dataset(melio_dir: Path, name: str, role: str, path: str) -> dict:
    """Register or update a dataset entry with role (`train`/`dev`/`test`) and lineage hash."""
    if role not in VALID_ROLES:
        raise ValueError(f"Invalid dataset role '{role}'. Use: train, dev, or test.")
    project_root = project_root_from_melio(melio_dir)
    resolved = safe_realpath(path, base=project_root)
    reg = load_registry(melio_dir)
    entry = {
        "name": name,
        "role": role,
        "path": path,
        "resolved_path": str(resolved),
        "lineage_hash": _lineage_hash(resolved),
        "overlap_audits": reg["datasets"].get(name, {}).get("overlap_audits", []),
        "registered_at": now_iso(),
    }
    reg["datasets"][name] = entry
    save_registry(melio_dir, reg)
    return entry


def register_metric(
    melio_dir: Path,
    metric_id: str,
    impl_path: str,
    direction: str,
    floor: float | None = None,
    ceiling: float | None = None,
    ref_name: str = "",
    ref_expected: float | None = None,
    ref_reproduced: float | None = None,
    sensitivity_notes: str = "",
) -> dict:
    """Register or update a metric with optimization direction, bounds, and reference value."""
    if direction not in VALID_DIRECTIONS:
        raise ValueError(f"Invalid direction '{direction}'. Use: min or max.")
    reg = load_registry(melio_dir)
    ref = None
    if ref_name or ref_expected is not None or ref_reproduced is not None:
        ref = {
            "name": ref_name or "reference",
            "expected": ref_expected,
            "reproduced": ref_reproduced,
        }
    entry = {
        "id": metric_id,
        "impl_path": impl_path,
        "direction": direction,
        "floor": floor,
        "ceiling": ceiling,
        "reference": ref,
        "sensitivity_notes": sensitivity_notes,
        "registered_at": now_iso(),
    }
    reg["metrics"][metric_id] = entry
    save_registry(melio_dir, reg)
    return entry


def parse_json_arg(raw: str, project_root: Path) -> dict:
    """Parse a JSON object from either a file path (relative to `project_root` or absolute) or inline JSON."""
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = project_root / candidate
    try:
        if candidate.is_file():
            return json.loads(candidate.read_text(encoding="utf-8"))
    except OSError:
        # Inline JSON strings exceeding path limits must fall through to json.loads.
        pass
    return json.loads(raw)


def compute_eval_hash(melio_dir: Path, metric_id: str, config: dict, lock: bool = False) -> str:
    """Compute a 12-char eval hash from `(git_sha, metric_id, config)`, optionally locking it and staling old picks."""
    reg = load_registry(melio_dir)
    if metric_id not in reg["metrics"]:
        raise KeyError(f"Metric '{metric_id}' is not registered. Run `melio metric register` first.")
    project_root = project_root_from_melio(melio_dir)
    sha = git_short_sha(project_root)
    payload = {
        "git_sha": sha,
        "metric_id": metric_id,
        "config": config,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    eval_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]

    reg["eval_configs"][eval_hash] = {
        "eval_hash": eval_hash,
        "metric_id": metric_id,
        "git_sha": sha,
        "config": config,
        "created_at": now_iso(),
    }

    if lock:
        for run in reg["runs"]:
            if run.get("metric_id") == metric_id and run.get("eval_hash") != eval_hash and run.get("picked"):
                run["stale"] = True
        update_state(melio_dir, locked_eval_hash=eval_hash)

    save_registry(melio_dir, reg)
    return eval_hash


def record_score(
    melio_dir: Path,
    *,
    run_name: str,
    metric_id: str,
    dataset: str,
    score: float,
    evidence: str,
    eval_hash: str | None = None,
    pick: bool = False,
    baseline: str = "",
    config_diff: str = "",
) -> dict:
    """Record a scored run with evidence validation and test-set pick prevention."""
    reg = load_registry(melio_dir)
    if metric_id not in reg["metrics"]:
        raise KeyError(f"Metric '{metric_id}' is not registered.")
    if dataset not in reg["datasets"]:
        raise KeyError(f"Dataset '{dataset}' is not registered.")
    ds_entry = reg["datasets"][dataset]
    if pick and ds_entry["role"] == "test":
        raise ValueError(
            f"Protocol violation: cannot pick a checkpoint/setting on test-role dataset '{dataset}'. Pick on dev only."
        )

    project_root = project_root_from_melio(melio_dir)
    ev_path = Path(evidence)
    if not ev_path.is_absolute():
        ev_path = project_root / ev_path
    if not ev_path.is_file() or ev_path.stat().st_size == 0:
        raise ValueError(f"Evidence file missing or empty: {ev_path}")

    state = load_state(melio_dir)
    active_hash = eval_hash or state.get("locked_eval_hash", "")
    if not active_hash:
        raise ValueError("No eval_hash provided and no locked_eval_hash in STATE.md. Run `melio eval-hash compute --lock`.")

    contamination_note = ""
    for audit in ds_entry.get("overlap_audits", []):
        if audit.get("overlap_count", 0) > 0:
            contamination_note = f"CONTAMINATED: {audit['overlap_count']} overlaps vs {audit['against']}"
            break

    short_id = f"R{len(reg['runs']) + 1:03d}"
    entry = {
        "short_id": short_id,
        "run_name": run_name,
        "baseline": baseline,
        "config_diff": config_diff,
        "metric_id": metric_id,
        "dataset": dataset,
        "dataset_role": ds_entry["role"],
        "eval_hash": active_hash,
        "score": float(score),
        "evidence": evidence,
        "picked": bool(pick),
        "stale": False,
        "contamination_note": contamination_note,
        "timestamp": now_iso(),
    }
    reg["runs"].append(entry)
    save_registry(melio_dir, reg)
    return entry


def render_results_md(
    reg: dict,
    *,
    metric_id: str | None = None,
    eval_hash: str | None = None,
) -> str:
    """Render hash-isolated results tables, optionally filtered by metric_id or eval_hash."""
    lines: list[str] = [
        "# MeLio Results Register",
        "",
        "*Tables are strictly isolated by `(metric_id, dataset, eval_hash)` — incompatible eval hashes are never mixed.*",
        "",
    ]
    runs = reg.get("runs") or []
    if metric_id is not None:
        runs = [r for r in runs if r.get("metric_id") == metric_id]
    if eval_hash is not None:
        runs = [r for r in runs if r.get("eval_hash") == eval_hash]
    if not runs:
        lines.append("*No matching scored runs recorded.*" if (metric_id or eval_hash) else "*No scored runs recorded yet.*")
        return "\n".join(lines) + "\n"

    grouped: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for r in runs:
        grouped[(r["metric_id"], r["dataset"], r["eval_hash"])].append(r)

    for (m_id, dataset, e_hash), group_runs in grouped.items():
        metric = reg.get("metrics", {}).get(m_id, {})
        direction = metric.get("direction", "min")
        ds_role = group_runs[0].get("dataset_role", "?")
        lines.append(
            f"## Metric `{m_id}` ({direction} is better) | Dataset `{dataset}` (`{ds_role}`) | eval_hash `{e_hash}`"
        )
        lines.append("")
        lines.append("| Run | Score | Flags | Timestamp | Evidence |")
        lines.append("|---|---:|---|---|---|")

        floor_label = "real-vs-real" if direction == "min" else "negative control"
        ceiling_label = "negative control" if direction == "min" else "positive control"
        if metric.get("floor") is not None:
            lines.append(f"| **[Floor]** ({floor_label}) | {metric['floor']:.4f} | `bound` | - | `{metric.get('impl_path', '')}` |")
        if metric.get("ceiling") is not None:
            lines.append(f"| **[Ceiling]** ({ceiling_label}) | {metric['ceiling']:.4f} | `bound` | - | `{metric.get('impl_path', '')}` |")
        ref = metric.get("reference")
        if ref and ref.get("reproduced") is not None:
            lines.append(
                f"| **[Reference: {ref.get('name', 'ref')}]** | {ref['reproduced']:.4f} | `expected={ref.get('expected')}` | - | `{metric.get('impl_path', '')}` |"
            )

        reverse = direction == "max"
        ordered = sorted(group_runs, key=lambda x: x["score"], reverse=reverse)
        for r in ordered:
            flags: list[str] = []
            if r.get("picked"):
                flags.append("[PICKED]")
            if r.get("stale"):
                flags.append("[STALE]")
            if r.get("contamination_note"):
                flags.append(f"[{r['contamination_note']}]")
            if r.get("dataset_role") == "test":
                flags.append("[DIAGNOSIS-ONLY: test set]")
            flag_str = " ".join(flags) if flags else "-"
            lines.append(
                f"| `{r['run_name']}` (`{r['short_id']}`) | {r['score']:.4f} | {flag_str} | `{r['timestamp'][:16]}` | `{r['evidence']}` |"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def current_dev_leader(melio_dir: Path) -> str:
    """Summarize the latest active (non-stale) dev-set run."""
    reg = load_registry(melio_dir)
    dev_runs = [r for r in reg.get("runs", []) if r.get("dataset_role") == "dev" and not r.get("stale")]
    if not dev_runs:
        return "No active dev-set runs recorded."
    latest = dev_runs[-1]
    return (
        f"Latest dev run: `{latest['run_name']}` = {latest['score']:.4f} "
        f"on `{latest['dataset']}` (`{latest['metric_id']}`, eval `{latest['eval_hash']}`)"
    )
