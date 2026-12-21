from __future__ import annotations

import json
from pathlib import Path

from .clock import now_iso
from .paths import MELIO_DIR_NAME

VALID_STAGES = (
    "idle",
    "frame",
    "ground",
    "blueprint",
    "iterate",
    "dissect",
    "audit",
    "distill",
)
VALID_SCOPES = ("none", "probe", "study", "campaign")
MAX_STATE_MD_LINES = 80

DEFAULT_POLICY = {
    "allowed_gpus": None,
    "protected_paths": [],
    "pid_only_kill": True,
    "enforcement": {
        "rm_protected": "deny",
        "non_pid_kill": "deny",
        "disallowed_gpu": "deny",
        "test_set_access": "ask",
        "train_without_spec": "ask",
    },
    "train_command_patterns": [
        r"\btrain(\.py|_\w*\.py)?\b",
        r"\baccelerate\s+launch\b",
        r"\btorchrun\b",
        r"\bdeepspeed\b",
    ],
    "reporting": {
        "report_on": ["score", "run_end", "crash", "decision"],
        "verify_visuals": True,
    },
}

DEFAULT_REGISTRY = {
    "datasets": {},
    "metrics": {},
    "eval_configs": {},
    "runs": [],
}


def default_state(project_name: str) -> dict:
    return {
        "project": project_name,
        "stage": "idle",
        "scope": "none",
        "active_spec": "",
        "active_plan": "",
        "locked_eval_hash": "",
        "active_hypotheses": [],
        "dissect_rungs_logged": [],
        "running_jobs": [],
        "open_decisions": [],
        "next_step": "Run `frame` to scope the next investigation or `dissect` to isolate an issue.",
        "updated_at": now_iso(),
    }


def _flatten(value: object) -> str:
    return " ".join(str(value).splitlines())


def render_state_md(state: dict) -> str:
    lines: list[str] = [
        f"# MeLio State — {_flatten(state.get('project', 'unnamed'))}",
        "",
        f"- **Updated:** `{_flatten(state.get('updated_at', ''))}`",
        f"- **Stage:** `{_flatten(state.get('stage', 'idle'))}` | **Scope:** `{_flatten(state.get('scope', 'none'))}`",
        f"- **Active Spec:** `{_flatten(state.get('active_spec') or 'none')}`",
        f"- **Active Plan:** `{_flatten(state.get('active_plan') or 'none')}`",
        f"- **Locked Eval Hash:** `{_flatten(state.get('locked_eval_hash') or 'none')}`",
        f"- **Active Hypotheses:** {', '.join(_flatten(h) for h in (state.get('active_hypotheses') or [])) or 'none'}",
    ]
    rungs = state.get("dissect_rungs_logged") or []
    if rungs:
        lines.append(f"- **Dissect Rungs Logged:** {', '.join(_flatten(r) for r in rungs)}")
    lines.append(f"- **Next Step:** {_flatten(state.get('next_step') or 'none')}")

    decisions = state.get("open_decisions") or []
    lines.extend(["", "## Open Decisions"])
    if not decisions:
        lines.append("- None")
    else:
        for d in decisions[:8]:
            lines.append(f"- {_flatten(d)}")
        if len(decisions) > 8:
            lines.append(f"- *(+{len(decisions) - 8} more in state.json)*")

    jobs = state.get("running_jobs") or []
    lines.extend(["", "## Running Jobs"])
    if not jobs:
        lines.append("- None")
    else:
        max_jobs = max(1, MAX_STATE_MD_LINES - len(lines) - 2)
        for j in jobs[:max_jobs]:
            eta = f" | ETA: {_flatten(j['eta'])}" if j.get("eta") else ""
            lines.append(
                f"- `{_flatten(j['id'])}` (PID `{_flatten(j['pid'])}`, GPUs `{_flatten(j.get('gpus', '-'))}`{eta}): `{_flatten(j['cmd'])}`"
            )
        if len(jobs) > max_jobs:
            lines.append(f"- *(+{len(jobs) - max_jobs} more running jobs in state.json)*")

    rendered_lines = "\n".join(lines).splitlines()
    if len(rendered_lines) > MAX_STATE_MD_LINES:
        rendered_lines = rendered_lines[: MAX_STATE_MD_LINES - 1] + ["- *(truncated; see .melio/state.json)*"]
    return "\n".join(rendered_lines) + "\n"


def save_state(melio_dir: Path, state: dict) -> Path:
    state["updated_at"] = now_iso()
    state_json = melio_dir / "state.json"
    state_json.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    state_md = melio_dir / "STATE.md"
    state_md.write_text(render_state_md(state), encoding="utf-8")
    return state_md


def load_state(melio_dir: Path) -> dict:
    state_json = melio_dir / "state.json"
    if not state_json.is_file():
        return default_state(melio_dir.parent.name)
    return json.loads(state_json.read_text(encoding="utf-8"))


def init_workspace(root: Path, project_name: str | None = None, force: bool = False) -> Path:
    root = root.resolve()
    melio_dir = root / MELIO_DIR_NAME
    melio_dir.mkdir(parents=True, exist_ok=True)
    (melio_dir / "specs").mkdir(exist_ok=True)
    (melio_dir / "plans").mkdir(exist_ok=True)

    proj = project_name or root.name
    if force or not (melio_dir / "state.json").is_file():
        save_state(melio_dir, default_state(proj))
    elif not (melio_dir / "STATE.md").is_file():
        save_state(melio_dir, load_state(melio_dir))

    if force or not (melio_dir / "findings.jsonl").is_file():
        (melio_dir / "findings.jsonl").write_text("", encoding="utf-8")
    if force or not (melio_dir / "FINDINGS.md").is_file():
        (melio_dir / "FINDINGS.md").write_text(
            "# MeLio Findings Log\n\n*Continuous dated log of hypotheses, findings, decisions, and retractions.*\n",
            encoding="utf-8",
        )

    if force or not (melio_dir / "registry.json").is_file():
        (melio_dir / "registry.json").write_text(
            json.dumps(DEFAULT_REGISTRY, indent=2) + "\n", encoding="utf-8"
        )
    if force or not (melio_dir / "RESULTS.md").is_file():
        (melio_dir / "RESULTS.md").write_text(
            "# MeLio Results Register\n\n*No scored runs recorded yet.*\n",
            encoding="utf-8",
        )

    if force or not (melio_dir / "policy.json").is_file():
        (melio_dir / "policy.json").write_text(
            json.dumps(DEFAULT_POLICY, indent=2) + "\n", encoding="utf-8"
        )

    if force or not (melio_dir / "lessons.json").is_file():
        (melio_dir / "lessons.json").write_text("[]\n", encoding="utf-8")
    if force or not (melio_dir / "LESSONS.md").is_file():
        (melio_dir / "LESSONS.md").write_text(
            "# MeLio Lessons\n\n*No lessons promoted yet.*\n", encoding="utf-8"
        )

    return melio_dir


def update_state(
    melio_dir: Path,
    *,
    stage: str | None = None,
    scope: str | None = None,
    active_spec: str | None = None,
    active_plan: str | None = None,
    locked_eval_hash: str | None = None,
    next_step: str | None = None,
    add_hypothesis: str | None = None,
    clear_hypotheses: bool = False,
    add_rung: str | None = None,
    clear_rungs: bool = False,
    add_decision: str | None = None,
    clear_decisions: bool = False,
) -> dict:
    state = load_state(melio_dir)
    if stage is not None:
        if stage not in VALID_STAGES:
            raise ValueError(f"Invalid stage '{stage}'. Must be one of: {', '.join(VALID_STAGES)}")
        state["stage"] = stage
    if scope is not None:
        if scope not in VALID_SCOPES:
            raise ValueError(f"Invalid scope '{scope}'. Must be one of: {', '.join(VALID_SCOPES)}")
        state["scope"] = scope
    if active_spec is not None:
        state["active_spec"] = active_spec
    if active_plan is not None:
        state["active_plan"] = active_plan
    if locked_eval_hash is not None:
        state["locked_eval_hash"] = locked_eval_hash
    if next_step is not None:
        state["next_step"] = next_step
    if clear_hypotheses:
        state["active_hypotheses"] = []
    if add_hypothesis and add_hypothesis not in state["active_hypotheses"]:
        state["active_hypotheses"].append(add_hypothesis)
    if clear_rungs:
        state["dissect_rungs_logged"] = []
    if add_rung and add_rung not in state["dissect_rungs_logged"]:
        state["dissect_rungs_logged"].append(add_rung)
    if clear_decisions:
        state["open_decisions"] = []
    if add_decision and add_decision not in state["open_decisions"]:
        state["open_decisions"].append(add_decision)
    save_state(melio_dir, state)
    return state


def add_job(
    melio_dir: Path, job_id: str, pid: int, gpus: str, cmd: str, eta: str = ""
) -> dict:
    state = load_state(melio_dir)
    jobs = [j for j in state.get("running_jobs", []) if j.get("id") != job_id]
    jobs.append(
        {
            "id": job_id,
            "pid": pid,
            "gpus": gpus,
            "cmd": cmd,
            "started_at": now_iso(),
            "eta": eta,
        }
    )
    state["running_jobs"] = jobs
    save_state(melio_dir, state)
    return state


def finish_job(melio_dir: Path, job_id: str) -> dict:
    state = load_state(melio_dir)
    state["running_jobs"] = [j for j in state.get("running_jobs", []) if j.get("id") != job_id]
    save_state(melio_dir, state)
    return state
