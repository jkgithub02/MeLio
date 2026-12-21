# MeLio Plugin Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build **MeLio**, a standalone, cross-platform (Antigravity + Claude Code) AI/ML research & engineering workflow plugin with 8 original skills (`compass`, `frame`, `ground`, `blueprint`, `iterate`, `dissect`, `audit`, `distill`), disk-first `.melio/` memory, dual-platform anti-amnesia & safety hooks, and a zero-dependency Python 3.10+ CLI.

**Architecture:** One shared Python 3.10+ stdlib engine (`scripts/melio.py` + `scripts/melio_core/`) owns all deterministic state transitions, continuous dated findings rendering, eval-hash invalidation, config-diff naming, overlap audits, artifact verification, and hook policy evaluation. Thin platform manifests (`plugin.json` + root `hooks.json` for Antigravity; `.claude-plugin/plugin.json` + `hooks/hooks.json` for Claude Code) invoke the engine via a cross-platform polyglot launcher (`hooks/run-melio.cmd`), while 8 focused `SKILL.md` files (+ 4 `dissect` probe reference packs) enforce the Beginning → Middle → End scientific workflow.

**Tech Stack:** Python 3.10+ standard library (`argparse`, `json`, `hashlib`, `pathlib`, `re`, `shutil`, `struct`, `zlib`, `csv`, `datetime`, `subprocess`, `unittest`), Markdown `SKILL.md` skills, JSON manifests/hooks, Windows/Unix polyglot `.cmd` launcher.

**Spec:** `docs/specs/2026-12-21-melio-plugin-design.md`

## Global Constraints

- Display name: **MeLio**; slug/CLI/workspace directory: `melio` / `scripts/melio.py` / `.melio/`.
- Python 3.10+ standard library only (zero third-party runtime or test dependencies).
- Must work identically on Windows (PowerShell / cmd) and Linux (bash / sh).
- Must support both Antigravity (`plugin.json` + root `hooks.json`) and Claude Code (`.claude-plugin/plugin.json` + `hooks/hooks.json`).
- Standalone with zero dependency on Superpowers; non-colliding skill names: `compass`, `frame`, `ground`, `blueprint`, `iterate`, `dissect`, `audit`, `distill`.
- `.melio/STATE.md` strictly bounded to ≤80 lines.
- `.melio/FINDINGS.md` must be a single continuous chronological log grouped by `## YYYY-MM-DD` date headers; retractions strike through the original dated entry and append a continuous `R-NNN` entry under the new date.
- `.melio/RESULTS.md` must never mix distinct `eval_hash`es in one table and must hard-block `--pick` on `test`-role datasets.
- Hooks must silently pass through (`allow` / `{}`) in repositories without `.melio/`.
- Every skill `SKILL.md` must include valid YAML frontmatter, an **Iron Law**, a `<HARD-GATE>`, and a **Rationalization Table**.

---

## File Map

- Create: `scripts/melio.py` — Unified CLI + hook entry point.
- Create: `scripts/melio_core/__init__.py` — Package marker & version.
- Create: `scripts/melio_core/paths.py` — `.melio/` discovery, safe realpath resolution.
- Create: `scripts/melio_core/clock.py` — System ISO timestamps, `YYYY-MM-DD` dates, `HH:MM`, git SHA.
- Create: `scripts/melio_core/state.py` — `init`, `state.json`, compact `STATE.md` renderer (≤80 lines).
- Create: `scripts/melio_core/findings.py` — Append-only `findings.jsonl`, evidence validation, continuous dated `FINDINGS.md` renderer.
- Create: `scripts/melio_core/registry.py` — `registry.json` (datasets, metrics, eval hashes, runs), stale-pick invalidation, hash-isolated `RESULTS.md` renderer.
- Create: `scripts/melio_core/naming.py` — Nested config-diff run name generator.
- Create: `scripts/melio_core/overlap.py` — Train/eval data-lineage overlap auditor.
- Create: `scripts/melio_core/artifacts.py` — Stdlib PNG blank-strip/tile verifier, CSV/JSON verifier.
- Create: `scripts/melio_core/ops.py` — Measured log-throughput ETA calculator & symlink-aware `storage-map`.
- Create: `scripts/melio_core/lessons.py` — Capped (≤30) deduplicated `LESSONS.md` store.
- Create: `scripts/melio_core/policy.py` — `.melio/policy.json` loader & `PreToolUse` command evaluator.
- Create: `scripts/melio_core/hooks.py` — Antigravity & Claude Code hook adapters.
- Create: `hooks/run-melio.cmd` — Cross-platform polyglot Windows/Unix Python launcher.
- Create: `plugin.json`, `hooks.json`, `.claude-plugin/plugin.json`, `hooks/hooks.json`, `rules/AGENTS.md` — Platform manifests & hook bindings.
- Create: `skills/{compass,frame,ground,blueprint,iterate,dissect,audit,distill}/SKILL.md` & `skills/dissect/references/{controls-and-bisection,protocol-and-parity,metric-sensitivity,domain-adapters}.md` — Workflow skills & probe references.
- Modify: `README.md` — Plugin overview, installation for Antigravity & Claude Code, CLI quick reference.
- Create: `tests/test_{state_and_init,findings,registry_and_results,naming_and_overlap,artifacts_and_ops,hooks_antigravity,hooks_claude,plugin_integrity}.py`.

---

### Task 1: Core Infrastructure, Workspace Init & State Engine

**Files:**
- Create: `scripts/melio_core/__init__.py`
- Create: `scripts/melio_core/paths.py`
- Create: `scripts/melio_core/clock.py`
- Create: `scripts/melio_core/state.py`
- Create: `scripts/melio.py`
- Test: `tests/test_state_and_init.py`

**Interfaces:**
- Consumes: Python 3.10+ stdlib.
- Produces:
  - `melio_core.paths.find_melio_dir(start: Path | None = None) -> Path | None`
  - `melio_core.paths.require_melio_dir(root: str | None = None) -> Path`
  - `melio_core.paths.project_root_from_melio(melio_dir: Path) -> Path`
  - `melio_core.clock.now_iso() -> str`, `today_str() -> str`, `git_short_sha(cwd: Path) -> str`
  - `melio_core.state.VALID_STAGES`, `VALID_SCOPES`
  - `melio_core.state.init_workspace(root: Path, project_name: str | None = None, force: bool = False) -> Path`
  - `melio_core.state.load_state(melio_dir: Path) -> dict`, `save_state(melio_dir: Path, state: dict) -> Path`
  - `melio_core.state.update_state(melio_dir: Path, **updates) -> dict`
  - `melio_core.state.add_job(melio_dir: Path, job_id: str, pid: int, gpus: str, cmd: str, eta: str = "") -> dict`
  - `melio_core.state.finish_job(melio_dir: Path, job_id: str) -> dict`
  - `melio_core.state.render_state_md(state: dict) -> str`
  - CLI `scripts/melio.py`: `init`, `state show`, `state set`, `state job-add`, `state job-done`.

- [ ] **Step 1: Write the failing test `tests/test_state_and_init.py`**

```python
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "scripts" / "melio.py"


def run_cli(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CLI), "--root", str(cwd), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )


class TestStateAndInit(unittest.TestCase):
    def test_init_creates_expected_layout_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res = run_cli(["init", "--name", "demo-proj"], root)
            self.assertEqual(res.returncode, 0, res.stderr)
            melio_dir = root / ".melio"
            for rel in [
                "state.json",
                "STATE.md",
                "findings.jsonl",
                "FINDINGS.md",
                "registry.json",
                "RESULTS.md",
                "policy.json",
                "lessons.json",
                "LESSONS.md",
            ]:
                self.assertTrue((melio_dir / rel).is_file(), f"Missing {rel}")
            self.assertTrue((melio_dir / "specs").is_dir())
            self.assertTrue((melio_dir / "plans").is_dir())

            # Mutate state and verify second init does not clobber
            res2 = run_cli(["state", "set", "--stage", "frame", "--scope", "study"], root)
            self.assertEqual(res2.returncode, 0, res2.stderr)
            res3 = run_cli(["init"], root)
            self.assertEqual(res3.returncode, 0, res3.stderr)
            state = json.loads((melio_dir / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["stage"], "frame")
            self.assertEqual(state["scope"], "study")

    def test_state_transitions_jobs_and_80_line_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init", "--name", "cap-test"], root)

            res = run_cli(
                [
                    "state",
                    "set",
                    "--stage",
                    "iterate",
                    "--scope",
                    "campaign",
                    "--spec",
                    ".melio/specs/2026-12-21-test-spec.md",
                    "--plan",
                    ".melio/plans/2026-12-21-test-plan.md",
                    "--eval-hash",
                    "abc123def456",
                    "--add-hypothesis",
                    "H-001",
                    "--add-decision",
                    "Confirm dev split freeze",
                    "--next",
                    "Run parity probe on dev",
                ],
                root,
            )
            self.assertEqual(res.returncode, 0, res.stderr)

            # Add 40 jobs to force the 80-line cap
            for i in range(40):
                r = run_cli(
                    [
                        "state",
                        "job-add",
                        "--id",
                        f"job-{i:02d}",
                        "--pid",
                        str(1000 + i),
                        "--gpus",
                        "0",
                        "--cmd",
                        f"python run_{i}.py",
                        "--eta",
                        "12m",
                    ],
                    root,
                )
                self.assertEqual(r.returncode, 0, r.stderr)

            md = (root / ".melio" / "STATE.md").read_text(encoding="utf-8")
            lines = md.splitlines()
            self.assertLessEqual(len(lines), 80, f"STATE.md exceeded 80 lines: {len(lines)}")
            self.assertIn("iterate", md)
            self.assertIn("abc123def456", md)

            r_done = run_cli(["state", "job-done", "--id", "job-00"], root)
            self.assertEqual(r_done.returncode, 0, r_done.stderr)
            state = json.loads((root / ".melio" / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(len(state["running_jobs"]), 39)

    def test_invalid_stage_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            res = run_cli(["state", "set", "--stage", "bogus"], root)
            self.assertNotEqual(res.returncode, 0)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_state_and_init.py -v`
Expected: FAIL because `scripts/melio.py` does not exist yet.

- [ ] **Step 3: Implement `scripts/melio_core/__init__.py`, `paths.py`, `clock.py`, `state.py`, and initial `scripts/melio.py`**

Implement `scripts/melio_core/__init__.py`:
```python
"""MeLio core engine (Python 3.10+ stdlib only)."""

__version__ = "1.0.0"
```

Implement `scripts/melio_core/paths.py`:
```python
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
```

Implement `scripts/melio_core/clock.py`:
```python
from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path


def now_dt() -> datetime:
    return datetime.now().astimezone()


def now_iso() -> str:
    return now_dt().isoformat(timespec="seconds")


def today_str() -> str:
    return now_dt().strftime("%Y-%m-%d")


def hhmm_from_iso(iso_ts: str) -> str:
    try:
        return datetime.fromisoformat(iso_ts).strftime("%H:%M")
    except ValueError:
        return iso_ts[11:16] if len(iso_ts) >= 16 else "00:00"


def git_short_sha(cwd: Path) -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=5,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return "nogit"
```

Implement `scripts/melio_core/state.py`:
```python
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


def render_state_md(state: dict) -> str:
    lines: list[str] = [
        f"# MeLio State — {state.get('project', 'unnamed')}",
        "",
        f"- **Updated:** `{state.get('updated_at', '')}`",
        f"- **Stage:** `{state.get('stage', 'idle')}` | **Scope:** `{state.get('scope', 'none')}`",
        f"- **Active Spec:** `{state.get('active_spec') or 'none'}`",
        f"- **Active Plan:** `{state.get('active_plan') or 'none'}`",
        f"- **Locked Eval Hash:** `{state.get('locked_eval_hash') or 'none'}`",
        f"- **Active Hypotheses:** {', '.join(state.get('active_hypotheses') or []) or 'none'}",
    ]
    rungs = state.get("dissect_rungs_logged") or []
    if rungs:
        lines.append(f"- **Dissect Rungs Logged:** {', '.join(rungs)}")
    lines.append(f"- **Next Step:** {state.get('next_step') or 'none'}")

    decisions = state.get("open_decisions") or []
    lines.extend(["", "## Open Decisions"])
    if not decisions:
        lines.append("- None")
    else:
        for d in decisions[:8]:
            lines.append(f"- {d}")
        if len(decisions) > 8:
            lines.append(f"- *(+{len(decisions) - 8} more in state.json)*")

    jobs = state.get("running_jobs") or []
    lines.extend(["", "## Running Jobs"])
    if not jobs:
        lines.append("- None")
    else:
        max_jobs = max(1, MAX_STATE_MD_LINES - len(lines) - 2)
        for j in jobs[:max_jobs]:
            eta = f" | ETA: {j['eta']}" if j.get("eta") else ""
            lines.append(
                f"- `{j['id']}` (PID `{j['pid']}`, GPUs `{j.get('gpus', '-')}`{eta}): `{j['cmd']}`"
            )
        if len(jobs) > max_jobs:
            lines.append(f"- *(+{len(jobs) - max_jobs} more running jobs in state.json)*")

    if len(lines) > MAX_STATE_MD_LINES:
        lines = lines[: MAX_STATE_MD_LINES - 1] + ["- *(truncated; see .melio/state.json)*"]
    return "\n".join(lines) + "\n"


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
```

Implement initial `scripts/melio.py` (with clean subparser architecture ready for Tasks 2–6):
```python
#!/usr/bin/env python3
"""MeLio deterministic CLI & lifecycle hook dispatcher (Python 3.10+ stdlib)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from melio_core import state as state_mod
from melio_core.paths import require_melio_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="melio", description="MeLio ML research workflow CLI")
    parser.add_argument("--root", default=None, help="Project root directory (defaults to CWD / parent .melio/)")
    sub = parser.add_subparsers(dest="group", required=True)

    # init
    p_init = sub.add_parser("init", help="Initialize .melio/ workspace")
    p_init.add_argument("--name", default=None, help="Project display name")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing .melio/ files")

    # state
    p_state = sub.add_parser("state", help="Inspect or update .melio/STATE.md")
    state_sub = p_state.add_subparsers(dest="action", required=True)
    state_sub.add_parser("show", help="Print STATE.md")

    p_sset = state_sub.add_parser("set", help="Update state fields and render STATE.md")
    p_sset.add_argument("--stage", default=None)
    p_sset.add_argument("--scope", default=None)
    p_sset.add_argument("--spec", default=None)
    p_sset.add_argument("--plan", default=None)
    p_sset.add_argument("--eval-hash", default=None)
    p_sset.add_argument("--next", dest="next_step", default=None)
    p_sset.add_argument("--add-hypothesis", default=None)
    p_sset.add_argument("--clear-hypotheses", action="store_true")
    p_sset.add_argument("--add-rung", default=None)
    p_sset.add_argument("--clear-rungs", action="store_true")
    p_sset.add_argument("--add-decision", default=None)
    p_sset.add_argument("--clear-decisions", action="store_true")

    p_jadd = state_sub.add_parser("job-add", help="Track a running job in STATE.md")
    p_jadd.add_argument("--id", required=True)
    p_jadd.add_argument("--pid", required=True, type=int)
    p_jadd.add_argument("--gpus", default="-")
    p_jadd.add_argument("--cmd", required=True)
    p_jadd.add_argument("--eta", default="")

    p_jdone = state_sub.add_parser("job-done", help="Remove a finished job from STATE.md")
    p_jdone.add_argument("--id", required=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.group == "init":
            root = Path(args.root).resolve() if args.root else Path.cwd().resolve()
            melio_dir = state_mod.init_workspace(root, project_name=args.name, force=args.force)
            print(f"Initialized MeLio workspace at {melio_dir}")
            return 0

        if args.group == "state":
            melio_dir = require_melio_dir(args.root)
            if args.action == "show":
                print((melio_dir / "STATE.md").read_text(encoding="utf-8"), end="")
                return 0
            if args.action == "set":
                state_mod.update_state(
                    melio_dir,
                    stage=args.stage,
                    scope=args.scope,
                    active_spec=args.spec,
                    active_plan=args.plan,
                    locked_eval_hash=args.eval_hash,
                    next_step=args.next_step,
                    add_hypothesis=args.add_hypothesis,
                    clear_hypotheses=args.clear_hypotheses,
                    add_rung=args.add_rung,
                    clear_rungs=args.clear_rungs,
                    add_decision=args.add_decision,
                    clear_decisions=args.clear_decisions,
                )
                print(f"Updated {melio_dir / 'STATE.md'}")
                return 0
            if args.action == "job-add":
                state_mod.add_job(melio_dir, args.id, args.pid, args.gpus, args.cmd, args.eta)
                print(f"Tracked job {args.id}")
                return 0
            if args.action == "job-done":
                state_mod.finish_job(melio_dir, args.id)
                print(f"Closed job {args.id}")
                return 0
    except Exception as exc:
        print(f"melio error: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_state_and_init.py -v`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add scripts/melio.py scripts/melio_core/__init__.py scripts/melio_core/paths.py scripts/melio_core/clock.py scripts/melio_core/state.py tests/test_state_and_init.py
git commit -m "feat: add MeLio workspace init and STATE.md engine"
```

---

### Task 2: Continuous Dated Findings Ledger (`findings.py`)

**Files:**
- Create: `scripts/melio_core/findings.py`
- Modify: `scripts/melio.py` (wire `finding add`, `finding retract`, `finding list`)
- Test: `tests/test_findings.py`

**Interfaces:**
- Consumes: `melio_core.clock`, `melio_core.paths`, `melio_core.state.load_state`, `melio_core.state.update_state`.
- Produces:
  - `melio_core.findings.add_finding(melio_dir: Path, *, kind: str, status: str, claim: str, evidence: str = "", cmd: str = "", hypothesis_id: str = "", rung: str = "", eval_hash: str | None = None, date_override: str | None = None) -> dict`
  - `melio_core.findings.retract_finding(melio_dir: Path, target_id: str, reason: str, evidence: str = "", date_override: str | None = None) -> dict`
  - `melio_core.findings.load_findings(melio_dir: Path) -> list[dict]`
  - `melio_core.findings.render_findings_md(entries: list[dict]) -> str`
  - `melio_core.findings.recent_digest(melio_dir: Path, limit: int = 5) -> str`
  - CLI: `finding add`, `finding retract`, `finding list`.

- [ ] **Step 1: Write the failing test `tests/test_findings.py`**

```python
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "scripts" / "melio.py"


def run_cli(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CLI), "--root", str(cwd), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )


class TestFindings(unittest.TestCase):
    def test_verified_requires_existing_nonempty_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)

            # Missing evidence file must fail
            r_missing = run_cli(
                [
                    "finding",
                    "add",
                    "--kind",
                    "finding",
                    "--status",
                    "verified",
                    "--claim",
                    "CFG=1 beats CFG=2",
                    "--evidence",
                    "logs/missing.txt",
                ],
                root,
            )
            self.assertNotEqual(r_missing.returncode, 0)

            # Empty evidence file must fail
            empty_log = root / "empty.txt"
            empty_log.write_text("", encoding="utf-8")
            r_empty = run_cli(
                [
                    "finding",
                    "add",
                    "--kind",
                    "finding",
                    "--status",
                    "verified",
                    "--claim",
                    "CFG=1 beats CFG=2",
                    "--evidence",
                    str(empty_log),
                ],
                root,
            )
            self.assertNotEqual(r_empty.returncode, 0)

    def test_continuous_dated_log_and_retraction_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            ev1 = root / "ev1.log"
            ev1.write_text("HWD=0.917\n", encoding="utf-8")
            ev2 = root / "ev2.log"
            ev2.write_text("spacing shifted by threshold 128\n", encoding="utf-8")

            r_h = run_cli(
                [
                    "finding",
                    "add",
                    "--kind",
                    "hypothesis",
                    "--status",
                    "open",
                    "--claim",
                    "CFG=2 degrades ink tone",
                    "--date",
                    "2026-12-21",
                ],
                root,
            )
            self.assertEqual(r_h.returncode, 0, r_h.stderr)
            self.assertIn("H-001", r_h.stdout)

            r_f = run_cli(
                [
                    "finding",
                    "add",
                    "--kind",
                    "finding",
                    "--status",
                    "verified",
                    "--claim",
                    "KEEP_TONE alone improves HWD by 0.08",
                    "--evidence",
                    "ev1.log",
                    "--cmd",
                    "python eval.py --keep-tone",
                    "--hypothesis",
                    "H-001",
                    "--rung",
                    "R6-inference-sweep",
                    "--date",
                    "2026-12-21",
                ],
                root,
            )
            self.assertEqual(r_f.returncode, 0, r_f.stderr)
            self.assertIn("F-001", r_f.stdout)

            # Retract on a later date
            r_ret = run_cli(
                [
                    "finding",
                    "retract",
                    "F-001",
                    "--reason",
                    "Confounded by pitch threshold 128",
                    "--evidence",
                    "ev2.log",
                    "--date",
                    "2026-12-22",
                ],
                root,
            )
            self.assertEqual(r_ret.returncode, 0, r_ret.stderr)
            self.assertIn("R-001", r_ret.stdout)

            md = (root / ".melio" / "FINDINGS.md").read_text(encoding="utf-8")
            # Both dates appear in continuous chronological order
            idx_21 = md.find("## 2026-12-21")
            idx_22 = md.find("## 2026-12-22")
            self.assertGreater(idx_21, -1)
            self.assertGreater(idx_22, idx_21)
            # Original line struck through with pointer, new retraction appended under 2026-12-22
            self.assertIn("~~KEEP_TONE alone improves HWD by 0.08~~", md)
            self.assertIn("retracted 2026-12-22 -> R-001", md)
            self.assertIn("R-001", md[idx_22:])
            self.assertIn("Confounded by pitch threshold 128", md[idx_22:])

            # Retracting twice fails
            r_ret2 = run_cli(["finding", "retract", "F-001", "--reason", "dup"], root)
            self.assertNotEqual(r_ret2.returncode, 0)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_findings.py -v`
Expected: FAIL because `finding` subcommand and `melio_core/findings.py` do not exist.

- [ ] **Step 3: Implement `scripts/melio_core/findings.py` and wire `finding` in `scripts/melio.py`**

Implement `scripts/melio_core/findings.py`:
```python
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
```

Wire the `finding` command group (`add`, `retract`, `list`) into `scripts/melio.py`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_findings.py -v`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add scripts/melio_core/findings.py scripts/melio.py tests/test_findings.py
git commit -m "feat: add continuous dated FINDINGS.md ledger with retractions and evidence checks"
```

---

### Task 3: Registry, Eval-Hash Invalidation & Hash-Isolated Results (`registry.py`)

**Files:**
- Create: `scripts/melio_core/registry.py`
- Modify: `scripts/melio.py` (wire `dataset register`, `metric register`, `eval-hash compute`, `run score`, `results render`)
- Test: `tests/test_registry_and_results.py`

**Interfaces:**
- Consumes: `melio_core.clock`, `melio_core.paths`, `melio_core.state.load_state`, `melio_core.state.update_state`.
- Produces:
  - `melio_core.registry.load_registry(melio_dir: Path) -> dict`, `save_registry(melio_dir: Path, reg: dict) -> Path`
  - `melio_core.registry.register_dataset(melio_dir: Path, name: str, role: str, path: str) -> dict`
  - `melio_core.registry.register_metric(melio_dir: Path, metric_id: str, impl_path: str, direction: str, floor: float | None = None, ceiling: float | None = None, ref_name: str = "", ref_expected: float | None = None, ref_reproduced: float | None = None, sensitivity_notes: str = "") -> dict`
  - `melio_core.registry.compute_eval_hash(melio_dir: Path, metric_id: str, config: dict, lock: bool = False) -> str`
  - `melio_core.registry.record_score(melio_dir: Path, *, run_name: str, metric_id: str, dataset: str, score: float, evidence: str, eval_hash: str | None = None, pick: bool = False, baseline: str = "", config_diff: str = "") -> dict`
  - `melio_core.registry.render_results_md(reg: dict) -> str`
  - `melio_core.registry.current_dev_leader(melio_dir: Path) -> str`

- [ ] **Step 1: Write the failing test `tests/test_registry_and_results.py`**

```python
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "scripts" / "melio.py"


def run_cli(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CLI), "--root", str(cwd), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )


class TestRegistryAndResults(unittest.TestCase):
    def test_eval_hash_stale_invalidation_and_test_pick_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)

            ev = root / "score.json"
            ev.write_text('{"hwd": 0.917}\n', encoding="utf-8")
            (root / "dev_data").mkdir()
            (root / "test_data").mkdir()

            self.assertEqual(
                run_cli(["dataset", "register", "casia_dev", "--role", "dev", "--path", "dev_data"], root).returncode,
                0,
            )
            self.assertEqual(
                run_cli(["dataset", "register", "icdar_test", "--role", "test", "--path", "test_data"], root).returncode,
                0,
            )
            self.assertEqual(
                run_cli(
                    [
                        "metric",
                        "register",
                        "official_hwd",
                        "--impl",
                        "eval/hwd.py",
                        "--direction",
                        "min",
                        "--floor",
                        "0.212",
                        "--ceiling",
                        "1.213",
                        "--ref-name",
                        "TGC-Diff",
                        "--ref-expected",
                        "0.630",
                        "--ref-reproduced",
                        "0.630",
                    ],
                    root,
                ).returncode,
                0,
            )

            r_h1 = run_cli(
                ["eval-hash", "compute", "--metric", "official_hwd", "--config", '{"cfg": 2}', "--lock"],
                root,
            )
            self.assertEqual(r_h1.returncode, 0, r_h1.stderr)
            h1 = r_h1.stdout.strip()
            self.assertEqual(len(h1), 12)

            # Pick on dev succeeds
            r_dev = run_cli(
                [
                    "run",
                    "score",
                    "--run",
                    "Authors-CFG2",
                    "--metric",
                    "official_hwd",
                    "--dataset",
                    "casia_dev",
                    "--score",
                    "1.108",
                    "--evidence",
                    "score.json",
                    "--pick",
                ],
                root,
            )
            self.assertEqual(r_dev.returncode, 0, r_dev.stderr)

            # Pick on test MUST FAIL
            r_test_pick = run_cli(
                [
                    "run",
                    "score",
                    "--run",
                    "Authors-CFG2",
                    "--metric",
                    "official_hwd",
                    "--dataset",
                    "icdar_test",
                    "--score",
                    "1.050",
                    "--evidence",
                    "score.json",
                    "--pick",
                ],
                root,
            )
            self.assertNotEqual(r_test_pick.returncode, 0)

            # Lock a new eval hash -> old pick becomes STALE
            r_h2 = run_cli(
                ["eval-hash", "compute", "--metric", "official_hwd", "--config", '{"cfg": 1}', "--lock"],
                root,
            )
            self.assertEqual(r_h2.returncode, 0, r_h2.stderr)
            h2 = r_h2.stdout.strip()
            self.assertNotEqual(h1, h2)

            r_dev2 = run_cli(
                [
                    "run",
                    "score",
                    "--run",
                    "Authors-CFG1",
                    "--metric",
                    "official_hwd",
                    "--dataset",
                    "casia_dev",
                    "--score",
                    "0.917",
                    "--evidence",
                    "score.json",
                    "--pick",
                ],
                root,
            )
            self.assertEqual(r_dev2.returncode, 0, r_dev2.stderr)

            results_md = (root / ".melio" / "RESULTS.md").read_text(encoding="utf-8")
            # Separate tables per eval_hash, floor/ceiling/reference rows, STALE marker on old pick
            self.assertIn(f"eval_hash `{h1}`", results_md)
            self.assertIn(f"eval_hash `{h2}`", results_md)
            self.assertIn("[STALE]", results_md)
            self.assertIn("[Floor]", results_md)
            self.assertIn("[Ceiling]", results_md)
            self.assertIn("[Reference: TGC-Diff]", results_md)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_registry_and_results.py -v`
Expected: FAIL because `registry.py` and subcommands do not exist.

- [ ] **Step 3: Implement `scripts/melio_core/registry.py` and wire subcommands in `scripts/melio.py`**

Implement `scripts/melio_core/registry.py`:
```python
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
    path = melio_dir / "registry.json"
    if not path.is_file():
        return json.loads(json.dumps(DEFAULT_REGISTRY))
    return json.loads(path.read_text(encoding="utf-8"))


def save_registry(melio_dir: Path, reg: dict) -> Path:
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
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = project_root / candidate
    if candidate.is_file():
        return json.loads(candidate.read_text(encoding="utf-8"))
    return json.loads(raw)


def compute_eval_hash(melio_dir: Path, metric_id: str, config: dict, lock: bool = False) -> str:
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


def render_results_md(reg: dict) -> str:
    lines: list[str] = [
        "# MeLio Results Register",
        "",
        "*Tables are strictly isolated by `(metric_id, dataset, eval_hash)` — incompatible eval hashes are never mixed.*",
        "",
    ]
    runs = reg.get("runs") or []
    if not runs:
        lines.append("*No scored runs recorded yet.*")
        return "\n".join(lines) + "\n"

    grouped: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for r in runs:
        grouped[(r["metric_id"], r["dataset"], r["eval_hash"])].append(r)

    for (metric_id, dataset, eval_hash), group_runs in grouped.items():
        metric = reg.get("metrics", {}).get(metric_id, {})
        direction = metric.get("direction", "min")
        ds_role = group_runs[0].get("dataset_role", "?")
        lines.append(
            f"## Metric `{metric_id}` ({direction} is better) | Dataset `{dataset}` (`{ds_role}`) | eval_hash `{eval_hash}`"
        )
        lines.append("")
        lines.append("| Run | Score | Flags | Timestamp | Evidence |")
        lines.append("|---|---:|---|---|---|")

        if metric.get("floor") is not None:
            lines.append(f"| **[Floor]** (real-vs-real) | {metric['floor']:.4f} | `bound` | - | `{metric.get('impl_path', '')}` |")
        if metric.get("ceiling") is not None:
            lines.append(f"| **[Ceiling]** (negative control) | {metric['ceiling']:.4f} | `bound` | - | `{metric.get('impl_path', '')}` |")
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
    reg = load_registry(melio_dir)
    dev_runs = [r for r in reg.get("runs", []) if r.get("dataset_role") == "dev" and not r.get("stale")]
    if not dev_runs:
        return "No active dev-set runs recorded."
    latest = dev_runs[-1]
    return (
        f"Latest dev run: `{latest['run_name']}` = {latest['score']:.4f} "
        f"on `{latest['dataset']}` (`{latest['metric_id']}`, eval `{latest['eval_hash']}`)"
    )
```

Wire `dataset register`, `metric register`, `eval-hash compute`, `run score`, and `results render` into `scripts/melio.py`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_registry_and_results.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/melio_core/registry.py scripts/melio.py tests/test_registry_and_results.py
git commit -m "feat: add dataset/metric registry, eval-hash invalidation, and hash-isolated RESULTS.md"
```

---

### Task 4: Config-Diff Run Naming & Data-Lineage Overlap Audit (`naming.py`, `overlap.py`)

**Files:**
- Create: `scripts/melio_core/naming.py`
- Create: `scripts/melio_core/overlap.py`
- Modify: `scripts/melio.py` (wire `run name`, `dataset overlap`)
- Test: `tests/test_naming_and_overlap.py`

**Interfaces:**
- Consumes: `melio_core.registry.load_registry`, `melio_core.registry.save_registry`, `melio_core.registry.parse_json_arg`, `melio_core.clock.now_iso`, `melio_core.paths.project_root_from_melio`, `melio_core.paths.safe_realpath`.
- Produces:
  - `melio_core.naming.diff_configs(baseline: dict, run: dict) -> list[tuple[str, object, object]]`
  - `melio_core.naming.generate_run_name(baseline: dict, run: dict, prefix: str = "Base") -> str`
  - `melio_core.overlap.check_overlap(melio_dir: Path, train_name: str, eval_name: str, key_file_a: str | None = None, key_file_b: str | None = None) -> dict`

- [ ] **Step 1: Write the failing test `tests/test_naming_and_overlap.py`**

```python
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "scripts" / "melio.py"


def run_cli(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CLI), "--root", str(cwd), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )


class TestNamingAndOverlap(unittest.TestCase):
    def test_config_diff_run_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            base = '{"res": 64, "vae": "sd15", "sampler": {"cfg": 2}}'
            mod = '{"res": 128, "vae": "sd35", "sampler": {"cfg": 1}}'

            r = run_cli(["run", "name", "--baseline", base, "--run", mod, "--prefix", "Authors"], root)
            self.assertEqual(r.returncode, 0, r.stderr)
            name = r.stdout.strip()
            self.assertTrue(name.startswith("Authors-"))
            self.assertIn("res128", name)
            self.assertIn("vaesd35", name)
            self.assertIn("cfg1", name)

            r_same = run_cli(["run", "name", "--baseline", base, "--run", base, "--prefix", "Authors"], root)
            self.assertEqual(r_same.stdout.strip(), "Authors-baseline")

    def test_dataset_overlap_detects_leakage_and_tags_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            train_ids = root / "train_writers.txt"
            eval_ids = root / "eval_writers.txt"
            train_ids.write_text("w01\nw02\nw03\nw04\n", encoding="utf-8")
            eval_ids.write_text("w03\nw04\nw05\n", encoding="utf-8")

            run_cli(["dataset", "register", "train_a", "--role", "train", "--path", "train_writers.txt"], root)
            run_cli(["dataset", "register", "dev_a", "--role", "dev", "--path", "eval_writers.txt"], root)

            r_ov = run_cli(["dataset", "overlap", "train_a", "dev_a"], root)
            self.assertEqual(r_ov.returncode, 0, r_ov.stderr)
            payload = json.loads(r_ov.stdout)
            self.assertEqual(payload["overlap_count"], 2)
            self.assertAlmostEqual(payload["overlap_rate"], 2 / 3, places=3)

            reg = json.loads((root / ".melio" / "registry.json").read_text(encoding="utf-8"))
            self.assertEqual(reg["datasets"]["dev_a"]["overlap_audits"][0]["overlap_count"], 2)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_naming_and_overlap.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement `scripts/melio_core/naming.py` and `scripts/melio_core/overlap.py`, and wire into `scripts/melio.py`**

Implement `scripts/melio_core/naming.py`:
```python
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
```

Implement `scripts/melio_core/overlap.py`:
```python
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
                if row and not (idx == 0 and row[0].lower() in ("id", "key", "writer", "sample_id")):
                    keys.add(row[0].strip())
        return keys
    if suffix == ".jsonl":
        keys = set()
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            for k in ("id", "writer", "writer_id", "key", "text"):
                if k in obj:
                    keys.add(str(obj[k]).strip())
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
```

Wire `run name` and `dataset overlap` into `scripts/melio.py`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_naming_and_overlap.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/melio_core/naming.py scripts/melio_core/overlap.py scripts/melio.py tests/test_naming_and_overlap.py
git commit -m "feat: add config-diff run naming and dataset overlap contamination audit"
```

---

### Task 5: Artifact Verifier, Log-Throughput ETA, Storage Map & Lessons (`artifacts.py`, `ops.py`, `lessons.py`)

**Files:**
- Create: `scripts/melio_core/artifacts.py`
- Create: `scripts/melio_core/ops.py`
- Create: `scripts/melio_core/lessons.py`
- Modify: `scripts/melio.py` (wire `verify-artifact`, `eta`, `storage-map`, `lesson add/list`)
- Test: `tests/test_artifacts_and_ops.py`

**Interfaces:**
- Consumes: `melio_core.clock`, `melio_core.paths`.
- Produces:
  - `melio_core.artifacts.verify_artifact(path: Path, min_rows: int = 1, grid_rows: int = 0, grid_cols: int = 0) -> dict`
  - `melio_core.ops.compute_eta(log_path: Path, done_regex: str, total: int, window: int = 10) -> dict`
  - `melio_core.ops.inspect_storage(paths: list[str], base: Path) -> list[dict]`
  - `melio_core.lessons.add_lesson(melio_dir: Path, text: str, source: str = "") -> dict`
  - `melio_core.lessons.load_lessons(melio_dir: Path) -> list[dict]`

- [ ] **Step 1: Write the failing test `tests/test_artifacts_and_ops.py`**

```python
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "scripts" / "melio.py"


def run_cli(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CLI), "--root", str(cwd), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )


def write_rgb_png(path: Path, width: int, height: int, row_colors: list[tuple[int, int, int]]) -> None:
    """Create a valid 8-bit RGB PNG using Python stdlib only."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0
        r, g, b = row_colors[y]
        for x in range(width):
            # slight variation across x unless color is uniform white (255,255,255)
            if (r, g, b) == (255, 255, 255):
                raw.extend((255, 255, 255))
            else:
                raw.extend(((r + x) % 256, g, b))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b"")
    path.write_bytes(png)


class TestArtifactsAndOps(unittest.TestCase):
    def test_verify_png_catches_blank_grid_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = root / "good.png"
            bad = root / "bad.png"
            write_rgb_png(good, 8, 8, [(10, 20, 30)] * 8)
            write_rgb_png(bad, 8, 8, [(10, 20, 30)] * 4 + [(255, 255, 255)] * 4)

            r_ok = run_cli(["verify-artifact", str(good), "--grid-rows", "2", "--grid-cols", "1"], root)
            self.assertEqual(r_ok.returncode, 0, r_ok.stderr)

            r_bad = run_cli(["verify-artifact", str(bad), "--grid-rows", "2", "--grid-cols", "1"], root)
            self.assertNotEqual(r_bad.returncode, 0)
            self.assertIn("Blank tile", r_bad.stderr + r_bad.stdout)

    def test_verify_csv_catches_nan_and_empty_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_csv = root / "scores.csv"
            bad_csv.write_text("run,hwd\nbase,0.91\nbroken,NaN\n", encoding="utf-8")
            r = run_cli(["verify-artifact", str(bad_csv)], root)
            self.assertNotEqual(r.returncode, 0)

    def test_eta_and_storage_map_and_lessons(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            log = root / "eval.log"
            log.write_text(
                "2026-12-21T10:00:00 done=10\n"
                "2026-12-21T10:01:00 done=20\n"
                "2026-12-21T10:02:00 done=30\n",
                encoding="utf-8",
            )
            r_eta = run_cli(["eta", str(log), "--done-regex", r"done=(\d+)", "--total", "100"], root)
            self.assertEqual(r_eta.returncode, 0, r_eta.stderr)
            eta_data = json.loads(r_eta.stdout)
            self.assertAlmostEqual(eta_data["rate_per_min"], 10.0, places=2)
            self.assertAlmostEqual(eta_data["eta_minutes"], 7.0, places=2)

            r_sm = run_cli(["storage-map", str(root)], root)
            self.assertEqual(r_sm.returncode, 0, r_sm.stderr)
            sm = json.loads(r_sm.stdout)
            self.assertGreater(sm[0]["free_gb"], 0)

            r_l1 = run_cli(["lesson", "add", "--text", "Always check CFG against baseline sampler", "--source", "F-001"], root)
            self.assertEqual(r_l1.returncode, 0, r_l1.stderr)
            # Duplicate ignored
            run_cli(["lesson", "add", "--text", "Always check CFG against baseline sampler", "--source", "F-002"], root)
            lessons = json.loads((root / ".melio" / "lessons.json").read_text(encoding="utf-8"))
            self.assertEqual(len(lessons), 1)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_artifacts_and_ops.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement `artifacts.py`, `ops.py`, `lessons.py`, and wire into `scripts/melio.py`**

Implement `scripts/melio_core/artifacts.py` (pure-stdlib PNG decoder handling 8-bit grayscale/RGB/RGBA with PNG filters 0–4, plus CSV/TSV & JSON/JSONL validators):
```python
from __future__ import annotations

import csv
import json
import math
import struct
import zlib
from pathlib import Path


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _decode_png_stdlib(data: bytes) -> tuple[int, int, int, list[bytes]]:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG signature")
    pos = 8
    width = height = bit_depth = color_type = 0
    idat = bytearray()
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
            if interlace != 0:
                raise ValueError("Interlaced PNG requires Pillow for pixel inspection")
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break
    if width <= 0 or height <= 0:
        raise ValueError("PNG missing valid IHDR dimensions")
    bpp_map = {0: 1, 2: 3, 4: 2, 6: 4}
    if bit_depth != 8 or color_type not in bpp_map:
        return width, height, 0, []
    bpp = bpp_map[color_type]
    raw = zlib.decompress(bytes(idat))
    stride = width * bpp
    rows: list[bytes] = []
    prev = bytearray(stride)
    idx = 0
    for _ in range(height):
        ftype = raw[idx]
        idx += 1
        scan = bytearray(raw[idx : idx + stride])
        idx += stride
        if ftype == 1:
            for i in range(bpp, stride):
                scan[i] = (scan[i] + scan[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                scan[i] = (scan[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = scan[i - bpp] if i >= bpp else 0
                scan[i] = (scan[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                left = scan[i - bpp] if i >= bpp else 0
                up = prev[i]
                ul = prev[i - bpp] if i >= bpp else 0
                scan[i] = (scan[i] + _paeth(left, up, ul)) & 0xFF
        rows.append(bytes(scan))
        prev = scan
    return width, height, bpp, rows


def _is_tile_uniform(rows: list[bytes], bpp: int, x0: int, x1: int, y0: int, y1: int) -> bool:
    first = rows[y0][x0 * bpp : (x0 + 1) * bpp]
    for y in range(y0, y1):
        row = rows[y]
        for x in range(x0, x1):
            if row[x * bpp : (x + 1) * bpp] != first:
                return False
    return True


def verify_artifact(path: Path, min_rows: int = 1, grid_rows: int = 0, grid_cols: int = 0) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Artifact not found: {path}")
    size = path.stat().st_size
    if size == 0:
        raise ValueError(f"Artifact is empty (0 bytes): {path}")

    suffix = path.suffix.lower()
    if suffix == ".png":
        width, height, bpp, rows = _decode_png_stdlib(path.read_bytes())
        if bpp > 0 and rows:
            if _is_tile_uniform(rows, bpp, 0, width, 0, height):
                raise ValueError(f"Blank/uniform PNG image detected: {path}")
            if grid_rows > 0 and grid_cols > 0:
                tile_h = max(1, height // grid_rows)
                tile_w = max(1, width // grid_cols)
                for r in range(grid_rows):
                    for c in range(grid_cols):
                        y0, y1 = r * tile_h, min(height, (r + 1) * tile_h)
                        x0, x1 = c * tile_w, min(width, (c + 1) * tile_w)
                        if _is_tile_uniform(rows, bpp, x0, x1, y0, y1):
                            raise ValueError(f"Blank tile detected at row {r + 1}, col {c + 1} in {path}")
        return {"ok": True, "kind": "png", "width": width, "height": height, "bytes": size}

    if suffix in (".csv", ".tsv"):
        delim = "\t" if suffix == ".tsv" else ","
        with path.open("r", encoding="utf-8", newline="") as fh:
            rows_csv = list(csv.reader(fh, delimiter=delim))
        if len(rows_csv) < min_rows + 1:
            raise ValueError(f"CSV has fewer than {min_rows} data rows: {path}")
        ncols = len(rows_csv[0])
        for idx, row in enumerate(rows_csv[1:], start=2):
            if len(row) != ncols:
                raise ValueError(f"Inconsistent column count at line {idx} in {path}")
            if all(not cell.strip() for cell in row):
                raise ValueError(f"Blank row at line {idx} in {path}")
            for cell in row:
                low = cell.strip().lower()
                if low in ("nan", "inf", "-inf"):
                    raise ValueError(f"Invalid numeric value '{cell}' at line {idx} in {path}")
        return {"ok": True, "kind": "csv", "rows": len(rows_csv) - 1, "cols": ncols, "bytes": size}

    if suffix == ".json":
        obj = json.loads(path.read_text(encoding="utf-8"))
        if obj in ({}, [], None):
            raise ValueError(f"JSON artifact is empty: {path}")
        return {"ok": True, "kind": "json", "bytes": size}

    if suffix == ".jsonl":
        lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if len(lines) < min_rows:
            raise ValueError(f"JSONL has fewer than {min_rows} lines: {path}")
        for ln in lines:
            json.loads(ln)
        return {"ok": True, "kind": "jsonl", "rows": len(lines), "bytes": size}

    return {"ok": True, "kind": "file", "bytes": size}
```

Implement `scripts/melio_core/ops.py`:
```python
from __future__ import annotations

import os
import re
import shutil
from datetime import datetime
from pathlib import Path

ISO_PREFIX_RE = re.compile(r"(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:?\d{2}|Z)?)")


def compute_eta(log_path: Path, done_regex: str, total: int, window: int = 10) -> dict:
    if not log_path.is_file():
        raise FileNotFoundError(f"Log file not found: {log_path}")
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
```

Implement `scripts/melio_core/lessons.py`:
```python
from __future__ import annotations

import json
from pathlib import Path

from .clock import today_str

MAX_ACTIVE_LESSONS = 30


def load_lessons(melio_dir: Path) -> list[dict]:
    path = melio_dir / "lessons.json"
    if not path.is_file():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def render_lessons_md(lessons: list[dict]) -> str:
    lines = ["# MeLio Lessons", ""]
    if not lessons:
        lines.append("*No lessons promoted yet.*")
        return "\n".join(lines) + "\n"
    for item in lessons:
        src = f" *(from `{item['source']}`)*" if item.get("source") else ""
        lines.append(f"- `[{item['date']}]` {item['text']}{src}")
    return "\n".join(lines) + "\n"


def add_lesson(melio_dir: Path, text: str, source: str = "") -> dict:
    clean = text.strip()
    if not clean:
        raise ValueError("Lesson text cannot be empty.")
    lessons = load_lessons(melio_dir)
    for existing in lessons:
        if existing["text"].strip().lower() == clean.lower():
            return existing
    entry = {"date": today_str(), "text": clean, "source": source.strip()}
    lessons.append(entry)
    if len(lessons) > MAX_ACTIVE_LESSONS:
        overflow = lessons[:-MAX_ACTIVE_LESSONS]
        lessons = lessons[-MAX_ACTIVE_LESSONS:]
        arch_path = melio_dir / "lessons_archive.json"
        archived = json.loads(arch_path.read_text(encoding="utf-8")) if arch_path.is_file() else []
        archived.extend(overflow)
        arch_path.write_text(json.dumps(archived, indent=2) + "\n", encoding="utf-8")
    (melio_dir / "lessons.json").write_text(json.dumps(lessons, indent=2) + "\n", encoding="utf-8")
    (melio_dir / "LESSONS.md").write_text(render_lessons_md(lessons), encoding="utf-8")
    return entry
```

Wire `verify-artifact`, `eta`, `storage-map`, and `lesson add/list` into `scripts/melio.py`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_artifacts_and_ops.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/melio_core/artifacts.py scripts/melio_core/ops.py scripts/melio_core/lessons.py scripts/melio.py tests/test_artifacts_and_ops.py
git commit -m "feat: add artifact verifier, throughput ETA, storage-map, and capped lessons"
```

---

### Task 6: Policy Engine, Dual-Platform Hooks & Manifests (`policy.py`, `hooks.py`, `run-melio.cmd`, manifests)

**Files:**
- Create: `scripts/melio_core/policy.py`
- Create: `scripts/melio_core/hooks.py`
- Modify: `scripts/melio.py` (wire `hook <antigravity|claude> <event>`)
- Create: `hooks/run-melio.cmd`
- Create: `plugin.json`
- Create: `hooks.json`
- Create: `.claude-plugin/plugin.json`
- Create: `hooks/hooks.json`
- Create: `rules/AGENTS.md`
- Test: `tests/test_hooks_antigravity.py`
- Test: `tests/test_hooks_claude.py`

**Interfaces:**
- Consumes: `melio_core.paths`, `melio_core.state`, `melio_core.findings.recent_digest`, `melio_core.registry.load_registry`, `melio_core.registry.current_dev_leader`, `melio_core.clock`.
- Produces:
  - `melio_core.policy.evaluate_command(workspace: Path, command: str) -> tuple[str, str]` (returns `("allow"|"ask"|"deny", reason)`)
  - `melio_core.hooks.dispatch_hook(platform: str, event: str, payload: dict, plugin_root: Path) -> dict`
  - CLI: `python scripts/melio.py hook <antigravity|claude> <event>` reading JSON from stdin and printing JSON to stdout.

- [ ] **Step 1: Write the failing tests `tests/test_hooks_antigravity.py` and `tests/test_hooks_claude.py`**

`tests/test_hooks_antigravity.py`:
```python
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "scripts" / "melio.py"


def invoke_hook(platform: str, event: str, payload: dict) -> dict:
    res = subprocess.run(
        [sys.executable, str(CLI), "hook", platform, event],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"Hook failed: {res.stderr}"
    return json.loads(res.stdout)


def run_cli(args: list[str], cwd: Path) -> None:
    res = subprocess.run([sys.executable, str(CLI), "--root", str(cwd), *args], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


class TestAntigravityHooks(unittest.TestCase):
    def test_silent_passthrough_without_melio_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "rm -rf foo"}}},
            )
            self.assertEqual(out["decision"], "allow")

    def test_session_start_injects_compass_and_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init", "--name", "ag-test"], root)
            out = invoke_hook("antigravity", "SessionStart", {"workspacePaths": [tmp]})
            msg = out["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("MeLio State", msg)
            self.assertIn("ag-test", msg)

    def test_pretooluse_hybrid_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            protected = root / "important_data"
            protected.mkdir()
            policy_path = root / ".melio" / "policy.json"
            policy = json.loads(policy_path.read_text(encoding="utf-8"))
            policy["allowed_gpus"] = [0, 1]
            policy["protected_paths"] = ["important_data"]
            policy_path.write_text(json.dumps(policy), encoding="utf-8")
            (root / "test_split").mkdir()
            run_cli(["dataset", "register", "final_test", "--role", "test", "--path", "test_split"], root)

            # 1. Protected rm -> deny
            d1 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "rm -rf important_data"}}},
            )
            self.assertEqual(d1["decision"], "deny")

            # 2. Non-PID kill -> deny
            d2 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "pkill -f python"}}},
            )
            self.assertEqual(d2["decision"], "deny")

            # 3. Disallowed GPU -> deny
            d3 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "CUDA_VISIBLE_DEVICES=4 python run.py"}}},
            )
            self.assertEqual(d3["decision"], "deny")

            # 4. Test set access outside audit -> ask
            d4 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "python eval.py --data test_split"}}},
            )
            self.assertEqual(d4["decision"], "ask")

            # 5. Train without spec -> ask
            d5 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "CUDA_VISIBLE_DEVICES=0 python train.py"}}},
            )
            self.assertEqual(d5["decision"], "ask")

            # Once spec is active, allowed GPU train passes
            run_cli(["state", "set", "--stage", "iterate", "--spec", ".melio/specs/s.md"], root)
            d6 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "CUDA_VISIBLE_DEVICES=0 python train.py"}}},
            )
            self.assertEqual(d6["decision"], "allow")

    def test_stop_hook_is_one_shot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            # Touch findings.jsonl newer than STATE.md
            import os, time
            f_path = root / ".melio" / "findings.jsonl"
            s_path = root / ".melio" / "STATE.md"
            now = time.time()
            os.utime(s_path, (now - 10, now - 10))
            os.utime(f_path, (now, now))

            out1 = invoke_hook("antigravity", "Stop", {"workspacePaths": [tmp], "terminationReason": "NO_TOOL_CALL"})
            self.assertEqual(out1.get("decision"), "continue")

            # Second stop with unchanged STATE.md must not loop
            out2 = invoke_hook("antigravity", "Stop", {"workspacePaths": [tmp], "terminationReason": "NO_TOOL_CALL"})
            self.assertNotEqual(out2.get("decision"), "continue")


if __name__ == "__main__":
    unittest.main()
```

`tests/test_hooks_claude.py`:
```python
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "scripts" / "melio.py"


def invoke_hook(event: str, payload: dict) -> dict:
    res = subprocess.run(
        [sys.executable, str(CLI), "hook", "claude", event],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"Hook failed: {res.stderr}"
    return json.loads(res.stdout)


def run_cli(args: list[str], cwd: Path) -> None:
    res = subprocess.run([sys.executable, str(CLI), "--root", str(cwd), *args], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


class TestClaudeHooks(unittest.TestCase):
    def test_session_start_precompact_and_pretooluse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init", "--name", "cc-proj"], root)

            out_start = invoke_hook("SessionStart", {"cwd": tmp})
            self.assertEqual(out_start["hookSpecificOutput"]["hookEventName"], "SessionStart")
            self.assertIn("cc-proj", out_start["hookSpecificOutput"]["additionalContext"])

            out_compact = invoke_hook("PreCompact", {"cwd": tmp})
            self.assertEqual(out_compact["hookSpecificOutput"]["hookEventName"], "PreCompact")
            self.assertTrue((root / ".melio" / ".compact_snapshot.json").is_file())

            out_deny = invoke_hook("PreToolUse", {"cwd": tmp, "tool_input": {"command": "killall python"}})
            self.assertEqual(out_deny["hookSpecificOutput"]["permissionDecision"], "deny")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests/test_hooks_antigravity.py tests/test_hooks_claude.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement `policy.py`, `hooks.py`, `hooks/run-melio.cmd`, manifests, `rules/AGENTS.md`, and wire `hook` into `scripts/melio.py`**

Implement `scripts/melio_core/policy.py`:
```python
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
```

Implement `scripts/melio_core/hooks.py`:
```python
from __future__ import annotations

import json
from pathlib import Path

from .clock import git_short_sha, now_iso
from .findings import recent_digest
from .paths import find_melio_dir, project_root_from_melio
from .policy import evaluate_command
from .registry import current_dev_leader
from .state import load_state


def _workspace_from_payload(platform: str, payload: dict) -> Path | None:
    if platform == "antigravity":
        ws = payload.get("workspacePaths") or []
        return Path(ws[0]) if ws else None
    cwd = payload.get("cwd") or payload.get("workspace")
    return Path(cwd) if cwd else Path.cwd()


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
    workspace = _workspace_from_payload(platform, payload)

    if platform == "antigravity":
        if event == "SessionStart":
            ctx = _build_session_context(plugin_root, workspace)
            return {"injectSteps": [{"systemMessage": {"systemMessage": ctx}}]}
        if event == "PreToolUse":
            cmd = (payload.get("toolCall") or {}).get("args", {}).get("CommandLine", "")
            decision, reason = evaluate_command(workspace, cmd)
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
            cmd = (payload.get("tool_input") or {}).get("command", "")
            decision, reason = evaluate_command(workspace, cmd)
            out_inner: dict = {
                "hookEventName": "PreToolUse",
                "permissionDecision": decision,
            }
            if reason:
                out_inner["permissionDecisionReason"] = reason
            return {"hookSpecificOutput": out_inner}
        return {}

    return {}
```

Create `hooks/run-melio.cmd` (polyglot Windows/Unix Python launcher):
```bat
: << 'CMDBLOCK'
@echo off
set "HOOK_DIR=%~dp0"
set "MELIO_PY=%HOOK_DIR%..\scripts\melio.py"
where python >nul 2>nul
if %ERRORLEVEL% equ 0 (
    python "%MELIO_PY%" %*
    exit /b %ERRORLEVEL%
)
where py >nul 2>nul
if %ERRORLEVEL% equ 0 (
    py -3 "%MELIO_PY%" %*
    exit /b %ERRORLEVEL%
)
exit /b 0
CMDBLOCK

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MELIO_PY="${SCRIPT_DIR}/../scripts/melio.py"
if command -v python3 >/dev/null 2>&1; then
    exec python3 "${MELIO_PY}" "$@"
elif command -v python >/dev/null 2>&1; then
    exec python "${MELIO_PY}" "$@"
fi
exit 0
```

Create `plugin.json`:
```json
{
  "name": "MeLio",
  "description": "Structured empirical AI/ML research & engineering workflow plugin with anti-amnesia memory, controlled debugging, and eval integrity.",
  "version": "1.0.0"
}
```

Create `.claude-plugin/plugin.json`:
```json
{
  "name": "melio",
  "description": "MeLio: structured empirical AI/ML research & engineering workflow with anti-amnesia memory, controlled debugging, and eval integrity",
  "version": "1.0.0",
  "license": "MIT",
  "keywords": ["ml", "ai-research", "debugging", "evaluation", "workflow", "skills"]
}
```

Create root `hooks.json` (Antigravity native format):
```json
{
  "melio-lifecycle": {
    "SessionStart": [
      {
        "type": "command",
        "command": "hooks/run-melio.cmd hook antigravity SessionStart",
        "timeout": 15
      }
    ],
    "PreToolUse": [
      {
        "matcher": "run_command",
        "hooks": [
          {
            "type": "command",
            "command": "hooks/run-melio.cmd hook antigravity PreToolUse",
            "timeout": 10
          }
        ]
      }
    ],
    "Stop": [
      {
        "type": "command",
        "command": "hooks/run-melio.cmd hook antigravity Stop",
        "timeout": 10
      }
    ]
  }
}
```

Create `hooks/hooks.json` (Claude Code format):
```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|clear|compact",
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PLUGIN_ROOT}/hooks/run-melio.cmd\" hook claude SessionStart",
            "async": false
          }
        ]
      }
    ],
    "PreCompact": [
      {
        "matcher": "*",
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PLUGIN_ROOT}/hooks/run-melio.cmd\" hook claude PreCompact",
            "async": false
          }
        ]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PLUGIN_ROOT}/hooks/run-melio.cmd\" hook claude PreToolUse",
            "async": false
          }
        ]
      }
    ]
  }
}
```

Create `rules/AGENTS.md`:
```markdown
# MeLio Active Plugin

When working on AI/ML research, data pipelines, metrics, modeling, inference, or evaluation in this workspace:
1. Activate the `compass` skill first and read `.melio/STATE.md` (if present) before acting or asking re-contexting questions.
2. Never recall metrics, timestamps, or eval settings from chat memory—read `.melio/FINDINGS.md` and `.melio/RESULTS.md` or use `scripts/melio.py`.
```

Wire `hook <antigravity|claude> <event>` into `scripts/melio.py`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_hooks_antigravity.py tests/test_hooks_claude.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/melio_core/policy.py scripts/melio_core/hooks.py scripts/melio.py hooks/run-melio.cmd plugin.json hooks.json .claude-plugin/plugin.json hooks/hooks.json rules/AGENTS.md tests/test_hooks_antigravity.py tests/test_hooks_claude.py
git commit -m "feat: add Hybrid policy engine, dual-platform hooks, and plugin manifests"
```

---

### Task 7: The 8 MeLio Skills, 4 `dissect` Reference Packs, README & Integrity Tests

**Files:**
- Create: `skills/compass/SKILL.md`
- Create: `skills/frame/SKILL.md`
- Create: `skills/ground/SKILL.md`
- Create: `skills/blueprint/SKILL.md`
- Create: `skills/iterate/SKILL.md`
- Create: `skills/dissect/SKILL.md`
- Create: `skills/dissect/references/controls-and-bisection.md`
- Create: `skills/dissect/references/protocol-and-parity.md`
- Create: `skills/dissect/references/metric-sensitivity.md`
- Create: `skills/dissect/references/domain-adapters.md`
- Create: `skills/audit/SKILL.md`
- Create: `skills/distill/SKILL.md`
- Modify: `README.md`
- Test: `tests/test_plugin_integrity.py`

**Interfaces:**
- Consumes: CLI commands from Tasks 1–6 and manifests from Task 6.
- Produces: Complete skill library & automated structural validation tests.

- [ ] **Step 1: Write the failing test `tests/test_plugin_integrity.py`**

```python
import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SKILLS = [
    "compass",
    "frame",
    "ground",
    "blueprint",
    "iterate",
    "dissect",
    "audit",
    "distill",
]
EXPECTED_DISSECT_REFS = [
    "controls-and-bisection.md",
    "protocol-and-parity.md",
    "metric-sensitivity.md",
    "domain-adapters.md",
]


class TestPluginIntegrity(unittest.TestCase):
    def test_manifests_and_hooks_valid_json(self):
        for rel in [
            "plugin.json",
            "hooks.json",
            ".claude-plugin/plugin.json",
            "hooks/hooks.json",
        ]:
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing {rel}")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict)

        self.assertEqual(json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))["name"], "MeLio")
        self.assertTrue((REPO_ROOT / "hooks" / "run-melio.cmd").is_file())
        self.assertTrue((REPO_ROOT / "rules" / "AGENTS.md").is_file())

    def test_all_skills_have_frontmatter_iron_law_hard_gate_and_rationalization_table(self):
        for name in EXPECTED_SKILLS:
            skill_file = REPO_ROOT / "skills" / name / "SKILL.md"
            self.assertTrue(skill_file.is_file(), f"Missing skill: {name}")
            text = skill_file.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), f"{name}: missing YAML frontmatter")
            self.assertIn(f"name: {name}", text, f"{name}: mismatched frontmatter name")
            self.assertIn("description:", text, f"{name}: missing description")
            self.assertIn("## Iron Law", text, f"{name}: missing Iron Law")
            self.assertIn("<HARD-GATE>", text, f"{name}: missing <HARD-GATE>")
            self.assertIn("## Rationalization Table", text, f"{name}: missing Rationalization Table")
            self.assertIn("melio.py", text, f"{name}: must reference deterministic melio.py CLI")

    def test_dissect_reference_packs_exist(self):
        ref_dir = REPO_ROOT / "skills" / "dissect" / "references"
        for fname in EXPECTED_DISSECT_REFS:
            p = ref_dir / fname
            self.assertTrue(p.is_file(), f"Missing reference pack: {fname}")
            self.assertGreater(p.stat().st_size, 200, f"Reference pack too short: {fname}")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_plugin_integrity.py -v`
Expected: FAIL because `skills/` files do not exist yet.

- [ ] **Step 3: Author all 8 `SKILL.md` files, 4 `dissect/references/*.md` files, and `README.md`**

Each skill must be concise, authoritative, non-duplicative, and directly embed:
- `skills/compass/SKILL.md`: Always-on router, zero re-contexting from `.melio/STATE.md` + `FINDINGS.md` + `LESSONS.md`, defers pure SWE tasks cleanly, routes AI/ML work into `frame` → `ground` → `blueprint` → `iterate` → `audit` → `distill` or `dissect`.
- `skills/frame/SKILL.md`: Beginning 1 — **Probe / Study / Campaign** classification with one-way ratchet, Platt's Strong Inference (≥2 competing hypotheses), variable classification (scientific / nuisance / fixed), checks `FINDINGS.md` for past retractions, logs hypotheses via `melio.py finding add`, waits for human approval.
- `skills/ground/SKILL.md`: Beginning 2 — Karpathy + DiffBrush grounding: register dataset roles (`train/dev/test`) + `melio.py dataset overlap`, calibrate metrics (floor, ceiling, reproduced reference, sensitivity), baseline-protocol diff, lock `eval_hash` (`melio.py eval-hash compute --lock`), verify working simple baseline + negative controls, write `.melio/specs/YYYY-MM-DD-<topic>-spec.md`, self-review, wait for human approval.
- `skills/blueprint/SKILL.md`: Beginning 3 — Translate approved spec into placeholder-free `.melio/plans/YYYY-MM-DD-<topic>-plan.md` with exact files, probes, control checks, single-variable runs, compute budget, stop criteria, and verification commands.
- `skills/iterate/SKILL.md`: Middle 1 — Execute blueprint task-by-task; isolate noisy logs/probes in subagents to keep main context clean; Andrew Ng error-analysis ceiling sizing; single-variable changes + intermediate confound diffs; continuous dated logging via `melio.py finding add` & `melio.py run score`; live `STATE.md` updates.
- `skills/dissect/SKILL.md`: Middle 2 — 4-phase scientific debugging for both broken pipelines and metric gaps: (1) classify & stage-by-stage boundary instrumentation, (2) controls battery + cheap-first Rungs 0–8 (pointing to the 4 reference packs), (3) single-variable falsifying test + confound diff, (4) minimal source fix + regression probe + **3-strikes architectural stop**.
- `skills/dissect/references/controls-and-bisection.md`: Boundary stats template, 1-batch overfit, zero/shuffled negative controls, identity round-trip, oracle ground-truth substitution, intermediate confound diff.
- `skills/dissect/references/protocol-and-parity.md`: Baseline-protocol diff matrix, train/eval input parity test pattern, data-lineage overlap check.
- `skills/dissect/references/metric-sensitivity.md`: Controlled one-attribute perturbation probe, floor/ceiling calibration, Andrew Ng failure-mode taxonomy & ceiling table.
- `skills/dissect/references/domain-adapters.md`: Domain cues for Vision/Generative, LLM/NLP/Agents, Tabular/Time-Series/RL.
- `skills/audit/SKILL.md`: End 1 — 6-point evidence-before-claims gate: fresh stdout in current turn, `melio.py results render` hash parity, `dev`-only pick, intermediate confound diff, backward ablation / earned complexity, `melio.py verify-artifact` + visual check before sending.
- `skills/distill/SKILL.md`: End 2 — Periodic synthesis of continuous `FINDINGS.md` + `RESULTS.md` (verified vs. retracted claims, time-to-root-cause, wasted compute, broken artifacts, ETA error) and promoting recurring rules via `melio.py lesson add`.
- `README.md`: Clear installation instructions for Antigravity and Claude Code, skill lifecycle diagram, and `melio.py` CLI quick reference.

- [ ] **Step 4: Run full test suite**

Run: `python -m unittest discover -s tests -v`
Expected: ALL tests across all 8 test modules PASS with 0 failures.

- [ ] **Step 5: Commit**

```bash
git add skills/ README.md tests/test_plugin_integrity.py
git commit -m "feat: add 8 MeLio workflow skills, dissect probe packs, README, and integrity tests"
```
