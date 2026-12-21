from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from .clock import git_short_sha, hhmm_from_iso, now_iso, today_str
from .paths import project_root_from_melio
from .state import load_state, update_state

VALID_KINDS = ("hypothesis", "finding", "decision", "retraction")
VALID_STATUSES = ("open", "hypothesis", "verified", "supported", "rejected", "confounded", "retracted")
PREFIX_BY_KIND = {
    "hypothesis": "H",
    "finding": "F",
    "decision": "D",
    "retraction": "R",
}


def load_findings(melio_dir: Path) -> list[dict]:
    path = melio_dir / "findings.jsonl"
    if not path.is_file():
        return []
    entries: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            entries.append(json.loads(line))
    return entries


def _next_id(entries: list[dict], kind: str) -> str:
    prefix = PREFIX_BY_KIND[kind]
    max_num = 0
    for e in entries:
        eid = e.get("id", "")
        if eid.startswith(prefix + "-"):
            try:
                max_num = max(max_num, int(eid.split("-", 1)[1]))
            except ValueError:
                pass
    return f"{prefix}-{max_num + 1:03d}"


def _validate_evidence(project_root: Path, evidence: str) -> str:
    if not evidence.strip():
        raise ValueError("Verified/supported findings require a non-empty --evidence file path.")
    ev_path = Path(evidence)
    if not ev_path.is_absolute():
        ev_path = project_root / ev_path
    if not ev_path.is_file():
        raise FileNotFoundError(f"Evidence file does not exist: {ev_path}")
    if ev_path.stat().st_size == 0:
        raise ValueError(f"Evidence file is empty (0 bytes): {ev_path}")
    return evidence


def render_findings_md(entries: list[dict]) -> str:
    retractions_by_target: dict[str, dict] = {}
    for e in entries:
        if e.get("kind") == "retraction" and e.get("target_id"):
            retractions_by_target[e["target_id"]] = e

    grouped: dict[str, list[dict]] = defaultdict(list)
    for e in entries:
        grouped[e.get("date") or "unknown"].append(e)

    lines: list[str] = [
        "# MeLio Findings Log",
        "",
        "*Continuous dated log of hypotheses, findings, decisions, and retractions. Timestamps come from system clock; retractions stay visible.*",
        "",
    ]
    if not entries:
        lines.append("*No findings recorded yet.*")
        return "\n".join(lines) + "\n"

    for date_key in sorted(grouped.keys()):
        lines.append(f"## {date_key}")
        lines.append("")
        for e in grouped[date_key]:
            hhmm = hhmm_from_iso(e.get("timestamp", ""))
            eid = e["id"]
            kind = e["kind"]
            status = e["status"]
            claim = e["claim"]
            retraction = retractions_by_target.get(eid)

            meta_parts: list[str] = []
            if e.get("hypothesis_id"):
                meta_parts.append(f"hyp:`{e['hypothesis_id']}`")
            if e.get("rung"):
                meta_parts.append(f"rung:`{e['rung']}`")
            if e.get("eval_hash"):
                meta_parts.append(f"eval:`{e['eval_hash']}`")
            if e.get("git_sha"):
                meta_parts.append(f"git:`{e['git_sha']}`")
            if e.get("evidence"):
                meta_parts.append(f"ev:`{e['evidence']}`")
            if e.get("cmd"):
                meta_parts.append(f"cmd:`{e['cmd']}`")
            meta_str = f" ({'; '.join(meta_parts)})" if meta_parts else ""

            if kind == "retraction":
                target = e.get("target_id", "?")
                reason = e.get("reason") or claim
                lines.append(
                    f"- `[{hhmm}]` **{eid}** `[retraction]` Retracted **{target}**: {reason}{meta_str}"
                )
            elif retraction is not None:
                ret_date = retraction.get("date", "?")
                ret_id = retraction.get("id", "?")
                lines.append(
                    f"- `[{hhmm}]` **{eid}** `[retracted]` ~~{claim}~~ *(retracted {ret_date} -> {ret_id})*{meta_str}"
                )
            else:
                lines.append(
                    f"- `[{hhmm}]` **{eid}** `[{status}]` {claim}{meta_str}"
                )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _append_and_render(melio_dir: Path, entry: dict) -> list[dict]:
    jsonl_path = melio_dir / "findings.jsonl"
    with jsonl_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")
    entries = load_findings(melio_dir)
    (melio_dir / "FINDINGS.md").write_text(render_findings_md(entries), encoding="utf-8")
    return entries


def add_finding(
    melio_dir: Path,
    *,
    kind: str,
    status: str,
    claim: str,
    evidence: str = "",
    cmd: str = "",
    hypothesis_id: str = "",
    rung: str = "",
    eval_hash: str | None = None,
    date_override: str | None = None,
) -> dict:
    if kind not in VALID_KINDS or kind == "retraction":
        raise ValueError("Invalid kind. Use: hypothesis, finding, or decision.")
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status '{status}'. Must be one of: {', '.join(VALID_STATUSES)}")
    project_root = project_root_from_melio(melio_dir)
    if status in ("verified", "supported"):
        _validate_evidence(project_root, evidence)
    elif evidence:
        _validate_evidence(project_root, evidence)

    entries = load_findings(melio_dir)
    state = load_state(melio_dir)
    ts = now_iso()
    date_val = date_override or today_str()
    eid = _next_id(entries, kind)
    entry = {
        "id": eid,
        "kind": kind,
        "date": date_val,
        "timestamp": ts,
        "status": status,
        "claim": claim.strip(),
        "evidence": evidence.strip(),
        "cmd": cmd.strip(),
        "git_sha": git_short_sha(project_root),
        "eval_hash": (eval_hash if eval_hash is not None else state.get("locked_eval_hash", "")),
        "hypothesis_id": hypothesis_id.strip(),
        "rung": rung.strip(),
        "target_id": None,
        "reason": None,
    }
    _append_and_render(melio_dir, entry)

    if kind == "hypothesis" and status == "open":
        update_state(melio_dir, add_hypothesis=eid)
    if rung.strip():
        update_state(melio_dir, add_rung=rung.strip())
    return entry


def retract_finding(
    melio_dir: Path,
    target_id: str,
    reason: str,
    evidence: str = "",
    date_override: str | None = None,
) -> dict:
    entries = load_findings(melio_dir)
    target = next((e for e in entries if e.get("id") == target_id), None)
    if target is None:
        raise KeyError(f"Finding '{target_id}' not found.")
    if target.get("kind") == "retraction":
        raise ValueError(f"Cannot retract retraction entry '{target_id}'.")
    already = any(
        e.get("kind") == "retraction" and e.get("target_id") == target_id for e in entries
    )
    if already:
        raise ValueError(f"Finding '{target_id}' is already retracted.")
    project_root = project_root_from_melio(melio_dir)
    if evidence:
        _validate_evidence(project_root, evidence)

    state = load_state(melio_dir)
    eid = _next_id(entries, "retraction")
    entry = {
        "id": eid,
        "kind": "retraction",
        "date": date_override or today_str(),
        "timestamp": now_iso(),
        "status": "retracted",
        "claim": f"Retracted {target_id}: {reason.strip()}",
        "evidence": evidence.strip(),
        "cmd": "",
        "git_sha": git_short_sha(project_root),
        "eval_hash": state.get("locked_eval_hash", ""),
        "hypothesis_id": target.get("hypothesis_id", ""),
        "rung": "",
        "target_id": target_id,
        "reason": reason.strip(),
    }
    _append_and_render(melio_dir, entry)
    return entry


def recent_digest(melio_dir: Path, limit: int = 5) -> str:
    entries = load_findings(melio_dir)
    if not entries:
        return "No findings recorded yet."
    tail = entries[-limit:]
    lines = []
    for e in tail:
        lines.append(f"- [{e['date']}] {e['id']} ({e['status']}): {e['claim']}")
    return "\n".join(lines)
