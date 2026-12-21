from __future__ import annotations

import json
from pathlib import Path

from .clock import git_short_sha, now_iso
from .findings import recent_digest
from .paths import find_melio_dir, project_root_from_melio
from .policy import evaluate_command
from .registry import current_dev_leader
from .state import load_state


def fail_open_response(platform: str, event: str) -> dict:
    if platform == "antigravity" and event == "PreToolUse":
        # Antigravity requires `decision`; "allow" auto-approves the command, whereas "ask" defers to the Always-Allow cache.
        return {"decision": "ask"}
    # Claude Code: no decision. A PreToolUse "allow" skips the user's permission prompt, so fail-open must stay silent.
    return {}


def _workspace_from_payload(platform: str, payload: dict) -> Path | None:
    if platform == "antigravity":
        ws = payload.get("workspacePaths")
        if isinstance(ws, list) and ws and isinstance(ws[0], str) and ws[0].strip():
            return Path(ws[0])
        return None
    cwd = payload.get("cwd") or payload.get("workspace")
    return Path(cwd) if isinstance(cwd, str) and cwd.strip() else Path.cwd()


def _build_session_context(plugin_root: Path, workspace: Path | None) -> str:
    compass_path = plugin_root / "skills" / "compass" / "SKILL.md"
    compass_text = compass_path.read_text(encoding="utf-8") if compass_path.is_file() else ""
    parts = [
        "<MELIO_SESSION_CONTEXT>",
        compass_text.strip(),
    ]
    melio_dir = find_melio_dir(workspace) if workspace else None
    if melio_dir is not None:
        state_md = (melio_dir / "STATE.md").read_text(encoding="utf-8") if (melio_dir / "STATE.md").is_file() else ""
        lessons_md = (melio_dir / "LESSONS.md").read_text(encoding="utf-8") if (melio_dir / "LESSONS.md").is_file() else ""
        parts.extend(
            [
                "---",
                state_md.strip(),
                "---",
                "## Recent Findings Digest",
                recent_digest(melio_dir, limit=5),
                f"**Leader:** {current_dev_leader(melio_dir)}",
                "---",
                lessons_md.strip(),
            ]
        )
    parts.append("</MELIO_SESSION_CONTEXT>")
    return "\n\n".join(p for p in parts if p)


def _check_stop_nudge(workspace: Path | None, payload: dict) -> dict:
    if payload.get("terminationReason") != "NO_TOOL_CALL" or workspace is None:
        return {}
    melio_dir = find_melio_dir(workspace)
    if melio_dir is None:
        return {}
    state_md = melio_dir / "STATE.md"
    findings_jsonl = melio_dir / "findings.jsonl"
    if not state_md.is_file() or not findings_jsonl.is_file():
        return {}
    state_mtime = state_md.stat().st_mtime
    if findings_jsonl.stat().st_mtime <= state_mtime:
        return {}
    stamp_file = melio_dir / ".stop_nudge_stamp"
    stamp = f"{state_mtime:.6f}"
    if stamp_file.is_file() and stamp_file.read_text(encoding="utf-8").strip() == stamp:
        return {}
    stamp_file.write_text(stamp, encoding="utf-8")
    return {
        "decision": "continue",
        "reason": "[MeLio] New findings were logged since STATE.md was updated. Run `melio.py state set` so STATE.md stays current before finishing.",
    }


def _write_compact_snapshot(workspace: Path | None) -> bool:
    if workspace is None:
        return False
    melio_dir = find_melio_dir(workspace)
    if melio_dir is None:
        return False
    state = load_state(melio_dir)
    snap = {
        "captured_at": now_iso(),
        "git_sha": git_short_sha(project_root_from_melio(melio_dir)),
        "stage": state.get("stage"),
        "scope": state.get("scope"),
        "active_spec": state.get("active_spec"),
        "active_plan": state.get("active_plan"),
        "locked_eval_hash": state.get("locked_eval_hash"),
        "next_step": state.get("next_step"),
    }
    (melio_dir / ".compact_snapshot.json").write_text(json.dumps(snap, indent=2) + "\n", encoding="utf-8")
    return True


def dispatch_hook(platform: str, event: str, payload: dict, plugin_root: Path) -> dict:
    if not isinstance(payload, dict):
        payload = {}
    workspace = _workspace_from_payload(platform, payload)

    if platform == "antigravity":
        if event == "SessionStart":
            ctx = _build_session_context(plugin_root, workspace)
            return {"injectSteps": [{"systemMessage": {"systemMessage": ctx}}]}
        if event == "PreToolUse":
            tool_call = payload.get("toolCall")
            args_dict = tool_call.get("args") if isinstance(tool_call, dict) else None
            cmd = args_dict.get("CommandLine", "") if isinstance(args_dict, dict) else ""
            if not isinstance(cmd, str):
                cmd = ""
            decision, reason = evaluate_command(workspace, cmd)
            if decision == "allow":
                # Defer to Antigravity's normal permissions / Always-Allow cache ("allow" would auto-approve arbitrary commands).
                return {"decision": "ask"}
            out: dict = {"decision": decision}
            if reason:
                out["reason"] = reason
            return out
        if event == "Stop":
            return _check_stop_nudge(workspace, payload)
        return {}

    if platform == "claude":
        if event == "SessionStart":
            ctx = _build_session_context(plugin_root, workspace)
            return {
                "hookSpecificOutput": {
                    "hookEventName": "SessionStart",
                    "additionalContext": ctx,
                }
            }
        if event == "PreCompact":
            saved = _write_compact_snapshot(workspace)
            msg = (
                "[MeLio] Pre-compaction snapshot saved to .melio/.compact_snapshot.json. Ensure .melio/STATE.md is current."
                if saved
                else ""
            )
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreCompact",
                    "additionalContext": msg,
                }
            }
        if event == "PreToolUse":
            tool_input = payload.get("tool_input")
            cmd = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
            if not isinstance(cmd, str):
                cmd = ""
            decision, reason = evaluate_command(workspace, cmd)
            if decision == "allow":
                return {}   # defer to Claude Code's own permission rules ("allow" would auto-approve the command)
            out_inner: dict = {
                "hookEventName": "PreToolUse",
                "permissionDecision": decision,
            }
            if reason:
                out_inner["permissionDecisionReason"] = reason
            return {"hookSpecificOutput": out_inner}
        return {}

    return {}
