from __future__ import annotations

import json
import re
import shlex
from pathlib import Path

from .paths import find_melio_dir, project_root_from_melio, safe_realpath
from .registry import load_registry
from .state import DEFAULT_POLICY, load_state

GPU_ASSIGN_RE = re.compile(r"CUDA_VISIBLE_DEVICES\s*=\s*['\"]?([0-9,\s]+)['\"]?")
GPU_FLAG_RE = re.compile(r"--gpus?(?:-ids)?[=\s]+['\"]?([0-9,]+)['\"]?")
RM_RE = re.compile(r"(?:^|[;&|]\s*)(?:rm|Remove-Item|del)\s+(.+?)(?:[;&|]|$)", re.IGNORECASE)
NON_PID_KILL_RE = re.compile(r"(?:^|[;&|]\s*)(?:killall|pkill|Stop-Process\s+[^\n]*-Name)\b", re.IGNORECASE)


def load_policy(melio_dir: Path) -> dict:
    path = melio_dir / "policy.json"
    if not path.is_file():
        return json.loads(json.dumps(DEFAULT_POLICY))
    loaded = json.loads(path.read_text(encoding="utf-8"))
    merged = json.loads(json.dumps(DEFAULT_POLICY))
    merged.update(loaded)
    if "enforcement" in loaded:
        merged["enforcement"] = {**DEFAULT_POLICY["enforcement"], **loaded["enforcement"]}
    return merged


def _resolve_decision(mode: str, reason: str) -> tuple[str, str]:
    if mode == "deny":
        return "deny", reason
    if mode == "ask":
        return "ask", reason
    return "allow", ""


def _path_is_protected(target: Path, protected_roots: list[Path]) -> bool:
    for root in protected_roots:
        if target == root or root in target.parents:
            return True
    return False


def evaluate_command(workspace: Path | None, command: str) -> tuple[str, str]:
    if not workspace or not command.strip():
        return "allow", ""
    melio_dir = find_melio_dir(workspace)
    if melio_dir is None:
        return "allow", ""

    project_root = project_root_from_melio(melio_dir)
    policy = load_policy(melio_dir)
    enf = policy.get("enforcement", {})

    # 1. Protected path deletion
    prot_paths = [safe_realpath(p, base=project_root) for p in (policy.get("protected_paths") or [])]
    if prot_paths and enf.get("rm_protected", "deny") != "off":
        for m in RM_RE.finditer(command):
            try:
                tokens = shlex.split(m.group(1), posix=True)
            except ValueError:
                tokens = m.group(1).split()
            for tok in tokens:
                if tok.startswith("-"):
                    continue
                target = safe_realpath(tok, base=project_root)
                if _path_is_protected(target, prot_paths):
                    return _resolve_decision(
                        enf.get("rm_protected", "deny"),
                        f"[MeLio safety] Blocked deletion touching protected path '{tok}' -> '{target}'.",
                    )

    # 2. Non-PID kill
    if policy.get("pid_only_kill", True) and enf.get("non_pid_kill", "deny") != "off":
        if NON_PID_KILL_RE.search(command):
            return _resolve_decision(
                enf.get("non_pid_kill", "deny"),
                "[MeLio safety] Policy requires PID-only kill (`kill <PID>`), not killall/pkill.",
            )

    # 3. Disallowed GPUs
    allowed_gpus = policy.get("allowed_gpus")
    if allowed_gpus is not None and enf.get("disallowed_gpu", "deny") != "off":
        allowed_set = {int(g) for g in allowed_gpus}
        requested: set[int] = set()
        for pat in (GPU_ASSIGN_RE, GPU_FLAG_RE):
            for m in pat.finditer(command):
                for part in m.group(1).split(","):
                    part = part.strip()
                    if part.isdigit():
                        requested.add(int(part))
        bad = sorted(requested - allowed_set)
        if bad:
            return _resolve_decision(
                enf.get("disallowed_gpu", "deny"),
                f"[MeLio safety] Command requests disallowed GPU(s) {bad}; allowed_gpus={sorted(allowed_set)}.",
            )

    state = load_state(melio_dir)
    reg = load_registry(melio_dir)

    # 4. Test-set access outside audit stage
    if enf.get("test_set_access", "ask") != "off" and state.get("stage") != "audit":
        for ds_name, ds in reg.get("datasets", {}).items():
            if ds.get("role") != "test":
                continue
            ds_path = ds.get("path", "")
            if (ds_path and ds_path in command) or re.search(rf"\b{re.escape(ds_name)}\b", command):
                return _resolve_decision(
                    enf.get("test_set_access", "ask"),
                    f"[MeLio protocol] Command references test-role dataset '{ds_name}' while stage is '{state.get('stage')}'. Pick settings on dev; reserve test for `audit`.",
                )

    # 5. Training launch without spec/hypothesis or before dissect isolation
    if enf.get("train_without_spec", "ask") != "off":
        patterns = policy.get("train_command_patterns") or []
        is_train = any(re.search(pat, command) for pat in patterns)
        if is_train:
            has_contract = bool(state.get("active_spec")) or bool(state.get("active_hypotheses"))
            if not has_contract:
                return _resolve_decision(
                    enf.get("train_without_spec", "ask"),
                    "[MeLio protocol] Training launch detected without an active spec or hypothesis in .melio/STATE.md. Run `frame`/`ground` first.",
                )
            if state.get("stage") == "dissect" and len(state.get("dissect_rungs_logged") or []) < 3:
                return _resolve_decision(
                    enf.get("train_without_spec", "ask"),
                    "[MeLio protocol] In `dissect` stage with fewer than 3 diagnostic rungs logged. Complete cheap isolation controls before retraining.",
                )

    return "allow", ""
