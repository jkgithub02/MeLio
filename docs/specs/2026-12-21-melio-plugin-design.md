# MeLio Plugin Design Specification

**Date:** 2026-12-21
**Plugin Display Name:** MeLio
**Plugin Slug / CLI / State Dir:** `melio` / `scripts/melio.py` / `.melio/`
**Target Platforms:** Antigravity (native `plugin.json` + root `hooks.json`) and Claude Code (`.claude-plugin/plugin.json` + `hooks/hooks.json`), with portable `SKILL.md` files
**Runtime Requirements:** Python 3.10+ standard library only (no third-party dependencies required; optional Pillow support if installed)

---

## 1. Purpose & Design Philosophy

**MeLio** is a standalone, cross-platform AI agent plugin that enforces a rigorous, empirical research and engineering workflow for AI/ML work—from initial problem framing and data/evaluator grounding to controlled debugging, evidence-gated verification, and compounding memory.

It solves two systemic failure modes of AI coding agents in ML/AI projects:
1. **Context loss and on-the-spot hallucination:** Across long runs, compactions, and session restarts, agents forget earlier results, invent timestamps or metrics, resurrect retracted ideas, and mix incompatible evaluation configs.
2. **Undisciplined trial-and-error:** Agents launch expensive training or code changes before auditing data/metrics, verifying train/eval parity, isolating failing boundaries with controls, or checking for confounds.

MeLio combines:
- **Research craft from top empirical ML researchers** across the full **Beginning → Middle → End** arc:
  - *Beginning:* Competing hypotheses (John Platt's *Strong Inference*), variable classification (*Deep Learning Tuning Playbook*), data & evaluator mastery before complexity (Andrej Karpathy + real-world DiffBrush incidents), working baseline + negative controls (John Schulman).
  - *Middle:* Error-analysis ceiling sizing (Andrew Ng), single-variable disciplined iteration + intermediate confound diffs, boundary-by-boundary dissection with controls, and a continuous dated lab logbook (Schulman).
  - *End:* Adversarial falsification & backward ablation / earned complexity (Chris Olah, Neel Nanda), locked holdout verification, programmatic artifact checks, and periodic synthesis into durable lessons.
- **Behavioral enforcement mechanisms** proven to stop LLM drift: `<HARD-GATE>`s, Iron Laws, Rationalization Tables, one-way ceremony scaling (**Probe / Study / Campaign**), disk-first externalized state, deterministic Python tooling, and lifecycle hooks.
- **Clean standalone coexistence:** Zero dependency on Superpowers or any other plugin; all skills use original non-colliding names (`compass`, `frame`, `ground`, `blueprint`, `iterate`, `dissect`, `audit`, `distill`) and all workspace state lives inside `.melio/`.

---

## 2. Repository & Plugin Architecture

```text
melio/
├── plugin.json                     # Antigravity native manifest
├── hooks.json                      # Antigravity native lifecycle hooks (plugin root)
├── .claude-plugin/
│   └── plugin.json                 # Claude Code plugin manifest
├── hooks/
│   ├── hooks.json                  # Claude Code lifecycle hooks
│   └── run-melio.cmd               # Cross-platform polyglot Python launcher (Windows/Unix)
├── rules/
│   └── AGENTS.md                   # Lightweight pointer for Antigravity workspace rules
├── scripts/
│   ├── melio.py                    # Single CLI + hook entry point (Python 3.10+ stdlib)
│   └── melio_core/
│       ├── __init__.py
│       ├── paths.py                # Workspace discovery (.melio/ root), safe path resolution
│       ├── clock.py                # System-clock ISO timestamps & git SHA helpers
│       ├── state.py                # STATE.md structured store & compact renderer (<80 lines)
│       ├── findings.py             # findings.jsonl append-only store & continuous dated FINDINGS.md renderer
│       ├── registry.py             # registry.json (datasets, metrics, eval hashes, runs, checkpoints) & RESULTS.md
│       ├── naming.py               # Deterministic config-diff run naming (replaces codenames)
│       ├── overlap.py              # Train/eval data-lineage & contamination overlap checker
│       ├── artifacts.py            # Programmatic verify-before-send checks (PNG, BMP, CSV, JSON, text)
│       ├── ops.py                  # Log-throughput ETA calculator & symlink-resolving storage map
│       ├── lessons.py              # LESSONS.md curated rule store (capped & deduplicated)
│       ├── policy.py               # .melio/policy.json loader & PreToolUse command evaluator
│       └── hooks.py                # Dual-platform hook adapters (Antigravity & Claude Code JSON contracts)
├── skills/
│   ├── compass/SKILL.md            # Always-on orientation & anti-amnesia router
│   ├── frame/SKILL.md              # Beginning 1: scope, competing hypotheses, variable roles, approval gate
│   ├── ground/SKILL.md             # Beginning 2: data/lineage audit, metric calibration, baseline & spec contract
│   ├── blueprint/SKILL.md          # Beginning 3: placeholder-free bite-sized worklist (plan)
│   ├── iterate/SKILL.md            # Middle 1: disciplined execution, subagent isolation, error analysis, notebook
│   ├── dissect/
│   │   ├── SKILL.md                # Middle 2: 4-phase systematic debugging via boundary bisection & controls
│   │   └── references/
│   │       ├── controls-and-bisection.md
│   │       ├── protocol-and-parity.md
│   │       ├── metric-sensitivity.md
│   │       └── domain-adapters.md
│   ├── audit/SKILL.md              # End 1: falsification, backward ablation, evidence & artifact gate
│   └── distill/SKILL.md            # End 2: synthesis, retraction & compute retro, lesson promotion
├── docs/
│   └── specs/
│       └── 2026-12-21-melio-plugin-design.md
└── tests/
    ├── test_state_and_init.py
    ├── test_findings.py
    ├── test_registry_and_results.py
    ├── test_naming_and_overlap.py
    ├── test_artifacts_and_ops.py
    ├── test_hooks_antigravity.py
    ├── test_hooks_claude.py
    └── test_plugin_integrity.py
```

---

## 3. Workflow State Machine & The 8 Skills

### 3.1 End-to-End Lifecycle

Every AI/ML task enters through **`compass`** and follows one of two explicit tracks—**Beginning → Middle → End** for planned work, or **`dissect`** whenever something breaks, behaves unexpectedly, or trails expectations:

```text
[User Request] ──► compass (reads .melio/STATE.md + LESSONS.md; never guesses)
                     │
       ┌─────────────┴──────────────────────┐
       ▼                                    ▼
  [BEGINNING]                          [TROUBLE / GAP]
  1. frame     (scope, hypotheses,          │
                variable roles,             ▼
                human approval)         dissect
       │                                (1. boundary stats
  2. ground    (data/lineage audit,      2. controls & parity
                metric calibration,      3. single-var falsification
                baseline + spec)         4. source fix + 3-strikes)
       │                                    │
  3. blueprint (bite-sized worklist,        │
                controls, stop rules)       │
       │                                    │
       ▼                                    │
   [MIDDLE]                                 │
  4. iterate   (execute step-by-step, ◄─────┘
                subagent isolation,
                error-analysis ceiling,
                continuous FINDINGS.md)
       │
       ▼
    [END]
  5. audit     (6-point evidence gate,
                backward ablation,
                artifact verify)
       │
  6. distill   (periodic synthesis,
                compute/ETA retro,
                LESSONS.md promotion)
```

### 3.2 Ceremony Scaling (One-Way Ratchet)

Inside **`frame`**, every task is classified before any work begins, announced out loud, and approved by the human:
- **Probe:** A cheap, bounded feasibility or diagnostic check (minutes). Requires a 2–3 sentence question + probe plan + human nod. No spec or blueprint file. Results are logged to `FINDINGS.md`.
- **Study:** A focused single-variable intervention, data fix, or ablation on an already grounded pipeline/protocol. Requires a short in-chat contract (hypothesis ID, scientific vs. fixed variables, locked `eval_hash`, success/stop rule) + explicit human approval before execution.
- **Campaign:** A new project, new model/data/metric, architecture change, or multi-run investigation. Requires the full arc: `frame` → written spec in `ground` (`.melio/specs/YYYY-MM-DD-<topic>-spec.md`) → human approval → written worklist in `blueprint` (`.melio/plans/YYYY-MM-DD-<topic>-plan.md`) → `iterate` → `audit` → `distill`.

**One-way ratchet:** Hidden complexity discovered mid-task upgrades the scope (`Probe → Study → Campaign`); nothing downgrades mid-task.

### 3.3 Skill Specifications

Every `SKILL.md` contains: YAML frontmatter (`name`, `description`), **Overview**, **Iron Law**, **`<HARD-GATE>`**, **Step-by-Step Protocol** (with exact `melio.py` commands), **Red Flags / Rationalization Table**, and **State Transition** (`melio.py state set --stage ...`).

1. **`compass` (Always-On Bootstrap & Router)**
   - Injected automatically by `SessionStart` hooks.
   - **Iron Law:** Never act, recall numbers from memory, or ask re-contexting questions before checking `.melio/STATE.md` and selecting the active skill.
   - Defers pure non-ML software engineering tasks cleanly when the workspace has no `.melio/` and the user is not doing AI/ML work.

2. **`frame` (Beginning 1 — Problem Framing & Strong Inference)**
   - **Hard Gate:** No code, data mutation, or training launch until scope, goal, and plan are explicitly approved by the human.
   - Explores workspace context; checks `.melio/FINDINGS.md` so retracted/rejected directions are not repeated.
   - For **Study** and **Campaign**, requires **≥2 competing hypotheses** (Platt's *Strong Inference*) and explicit variable classification (*scientific*, *nuisance*, *fixed*) before proposing approaches.
   - Records approved hypotheses via `melio.py finding add --kind hypothesis ...`.

3. **`ground` (Beginning 2 — Data, Evaluator & Baseline Contract)**
   - **Hard Gate:** No complex modeling or baseline comparison before data lineage, metric calibration, and eval contract are registered and approved.
   - Enforces Karpathy + DiffBrush grounding checklist:
     1. Register datasets with explicit roles (`train`, `dev`, `test`) and run `melio.py dataset overlap` to detect entity/ID/text contamination.
     2. Register metrics with implementation path, direction, **positive control (floor)**, **negative control (ceiling)**, and reproduced reference score.
     3. Run/record a **baseline-protocol diff** (data, crop/tokenization, resolution, sampler/decoding, guidance, steps, preprocessing, metric version).
     4. Compute and lock `eval_hash` via `melio.py eval-hash compute`.
     5. Verify working simple baseline + sanity/negative controls (init loss, 1-batch overfit, zero/shuffled-input control, train/eval parity) before scaling.
   - Saves the contract to `.melio/specs/YYYY-MM-DD-<topic>-spec.md`, runs an inline self-review (no placeholders, no contradictions), and waits for explicit human approval.

4. **`blueprint` (Beginning 3 — Concrete Worklist & Verification Design)**
   - **Hard Gate:** Every requirement in the approved spec must map to an executable step; zero placeholders (`TBD`, `TODO`, "add validation").
   - Writes `.melio/plans/YYYY-MM-DD-<topic>-plan.md` with exact files, diagnostic probes, control checks, single-variable interventions, compute budgets, stop criteria, and verification commands.

5. **`iterate` (Middle 1 — Disciplined Execution & Continuous Lab Logbook)**
   - **Iron Law:** One scientific variable at a time; never mix `eval_hash`es; never pollute main context with raw log dumps.
   - Dispatches noisy probes, log inspection, and bounded implementation subtasks to fresh subagents when supported, capturing concise summaries + disk evidence paths.
   - Uses **Andrew Ng's error-analysis ceiling** (inspect failure cases, categorize, estimate ceiling per bucket) to prioritize the next intervention instead of guessing.
   - Logs every finding, decision, and scored run immediately via `melio.py finding add` / `melio.py run score`, and refreshes `STATE.md` at every milestone.
   - Diffs **intermediate pipeline statistics** (not only the final metric) after every change to catch confounds.

6. **`dissect` (Middle 2 — Systematic Debugging by Controls & Bisection)**
   - **Iron Law:** `NO FIXES AND NO RETRAINING BEFORE ROOT-CAUSE ISOLATION.`
   - 4-phase scientific debugging protocol covering both **pipeline/code/training failures** (NaN, divergence, shape/conditioning bugs, silent failure) and **metric/quality gaps**:
     - **Phase 1 — Classify & Boundary Bisection:** Categorize failure (*Crash/Instability*, *Silent Pipeline Bug*, *Metric/Quality Gap*). Instrument every pipeline stage boundary (`raw data → preprocess → dataloader → encoder → forward → loss/grads → postprocess → metric`) to locate the **exact first diverging stage**.
     - **Phase 2 — Controlled Isolation (Cheap-First Ladder):**
       - *Code/Training controls:* 1-batch overfit, zero/shuffled negative controls, identity/round-trip control, deterministic replay, git/config diff.
       - *Metric/Eval controls (Rungs 0–8):* Baseline reproduction → baseline-protocol diff → metric sensitivity perturbation probe → floor/ceiling bounds → stage-by-stage stats → train/eval input parity → `dev`-only inference/decoding sweep → **oracle substitution** (swap ground truth into one module at a time) → error/representation-space diagnostics.
     - **Phase 3 — Single-Variable Falsification & Confound Diff:** Log a single falsifiable hypothesis in `FINDINGS.md`, test minimally, diff intermediate outputs, mark `supported`, `rejected`, or `confounded`.
     - **Phase 4 — Minimal Source Fix, Regression Guard & 3-Strikes Stop:** Fix at the originating stage, add a cheap regression probe/test, and verify via `audit`. **3-Strikes Rule:** If ≥3 hypotheses fail or shift symptoms elsewhere, STOP immediately and escalate to the human to question the framing, data, or architecture.
   - Modular reference packs under `skills/dissect/references/`:
     - `controls-and-bisection.md`
     - `protocol-and-parity.md`
     - `metric-sensitivity.md`
     - `domain-adapters.md` (Vision/Generative, LLM/NLP/Agents, Tabular/Time-Series/RL)

7. **`audit` (End 1 — Falsification, Earned Complexity & Evidence Gate)**
   - **Iron Law:** `NO COMPLETION CLAIMS, CHECKPOINT PICKS, OR SENT ARTIFACTS WITHOUT FRESH VERIFICATION EVIDENCE.`
   - Enforces a 6-point verification gate:
     1. Fresh command stdout from the current turn (never recalled from earlier chat).
     2. Consistent `eval_hash` verified via `melio.py results render`.
     3. Selection strictly on `dev` (`test` evaluated at most once after freeze).
     4. Intermediate confound diff verified for every claimed improvement.
     5. Backward ablation / earned-complexity check for multi-component campaigns.
     6. Programmatic check (`melio.py verify-artifact`) + visual inspection for every plot, image sheet, or CSV before presenting to the human.

8. **`distill` (End 2 — Synthesis, Retrospective & Compounding Memory)**
   - Reviews the continuous dated `FINDINGS.md` and `RESULTS.md` over the day or milestone.
   - Produces a concise synthesis separating `verified` findings from `retracted` claims (with reasons), and records: time-to-root-cause, wasted compute, retracted claims, broken artifacts caught, and ETA accuracy.
   - Promotes recurring operational or methodological lessons into `.melio/LESSONS.md` via `melio.py lesson add` (capped at 30 concise rules).

---

## 4. Workspace Memory Schema (`.melio/`)

All files inside `.melio/` are human-readable UTF-8 and managed deterministically by `scripts/melio.py`.

### 4.1 `.melio/STATE.md` (and backing `.melio/state.json`)
- Machine-rendered markdown strictly bounded to **≤80 lines** so `SessionStart` injection stays fast and compact.
- Fields: `project`, `stage` (`idle|frame|ground|blueprint|iterate|dissect|audit|distill`), `scope` (`probe|study|campaign|none`), `active_spec`, `active_plan`, `locked_eval_hash`, `active_hypotheses` (list of IDs), `dissect_rungs_logged` (list of completed rung tags for current investigation), `running_jobs` (list of `{id, pid, gpus, cmd, started_at, eta}`), `open_decisions` (list), `next_step` (string), `updated_at` (system ISO timestamp).

### 4.2 `.melio/findings.jsonl` & Continuous Dated `.melio/FINDINGS.md`
- **`findings.jsonl`** is strictly append-only (one JSON object per line). Entries are never deleted or overwritten.
- Entry schema:
  ```json
  {
    "id": "F-001",
    "kind": "hypothesis | finding | decision | retraction",
    "date": "2026-12-21",
    "timestamp": "2026-12-21T10:56:55+08:00",
    "status": "open | hypothesis | verified | supported | rejected | confounded | retracted",
    "claim": "CFG=2 causes darker ink and thicker strokes, adding +0.191 HWD vs CFG=1.",
    "evidence": "logs/cfg_sweep_dev.json",
    "cmd": "python eval_sweep.py --cfg 1,2 --split dev",
    "git_sha": "a1b2c3d",
    "eval_hash": "e9f01a2b3c4d",
    "hypothesis_id": "H-001",
    "rung": "R6-inference-sweep",
    "target_id": null,
    "reason": null
  }
  ```
- **Continuous Dated Rendering (`FINDINGS.md`):**
  - Rendered chronologically as a **single continuous document grouped under `## YYYY-MM-DD` headings** (oldest date first, new entries appended continuously to the bottom).
  - Each entry line prints `[HH:MM]` + ID + status badge + claim + `eval_hash` + verified evidence path + command.
  - **Retractions:** Running `melio.py finding retract F-001 --reason "..." --evidence <path>` appends a new `kind: "retraction"` entry (`R-001`) under *today's* `## YYYY-MM-DD` heading AND renders the original `F-001` line under its original date struck through with `*(retracted YYYY-MM-DD → R-001)*`.
- **Evidence Validation Rule:** Setting `--status verified` or `--status supported` **fails with non-zero exit** unless `--evidence <path>` exists on disk and has size > 0 bytes (preventing fabricated citations).

### 4.3 `.melio/registry.json` & `.melio/RESULTS.md`
- **`registry.json`** stores four structured registries:
  - `datasets`: keyed by dataset name (`role: "train|dev|test"`, `path`, `lineage_hash`, `overlap_audits: [{against, overlap_count, overlap_rate, checked_at}]`).
  - `metrics`: keyed by metric ID (`impl_path`, `direction: "min|max"`, `floor`, `ceiling`, `reference: {name, expected, reproduced}`, `sensitivity_notes`).
  - `eval_configs`: keyed by 12-char SHA-256 `eval_hash` (`git_sha`, `metric_id`, `config` dict, `created_at`).
  - `runs`: list of scored run records (`run_name`, `short_id`, `baseline`, `config_diff`, `metric_id`, `dataset`, `dataset_role`, `eval_hash`, `score`, `evidence`, `picked: bool`, `stale: bool`, `contamination_note`, `timestamp`).
- **Hash-Change Invalidation:** Registering a new active `eval_hash` for a metric automatically marks all previous `picked: true` runs under older hashes for that metric as `stale: true`.
- **`RESULTS.md` Rendering Guarantees:**
  - Groups score tables strictly by `(metric_id, dataset, eval_hash)`. **Never mixes two `eval_hash`es in one table.**
  - Automatically inserts reference rows at the top of each table when registered: `[Floor]`, `[Ceiling]`, and `[Reference]`.
  - Prints explicit badges: `[STALE]`, `[CONTAMINATED: N overlaps]`, `[DIAGNOSIS-ONLY: test set]`, and `[PICKED]`.
  - Refuses `run pick` on any dataset whose registered role is `test` (exits non-zero with an explicit protocol error).

### 4.4 `.melio/policy.json`
Created by `melio.py init` with safe Hybrid defaults:
```json
{
  "allowed_gpus": null,
  "protected_paths": [],
  "pid_only_kill": true,
  "enforcement": {
    "rm_protected": "deny",
    "non_pid_kill": "deny",
    "disallowed_gpu": "deny",
    "test_set_access": "ask",
    "train_without_spec": "ask"
  },
  "train_command_patterns": [
    "\\btrain(\\.py|_\\w*\\.py)?\\b",
    "\\baccelerate\\s+launch\\b",
    "\\btorchrun\\b",
    "\\bdeepspeed\\b"
  ],
  "reporting": {
    "report_on": ["score", "run_end", "crash", "decision"],
    "verify_visuals": true
  }
}
```
Each rule in `enforcement` supports `"deny"`, `"ask"`, `"warn"`, or `"off"`.

### 4.5 `.melio/LESSONS.md` (and `.melio/lessons.json`)
- Stores curated, deduplicated lessons promoted by `distill` with real `date` and `source_finding_ids`.
- Hard-capped at 30 active lessons (archiving older ones to `.melio/lessons_archive.json` if exceeded) to keep startup context sharp.

---

## 5. Deterministic Python CLI (`scripts/melio.py`)

Single entry point (`python scripts/melio.py <group> <action> ...`) accepting `--root <project_dir>` (defaults to walking upward from CWD for `.melio/`, or CWD for `init`).

| Command | Purpose | Error / Edge-Case Behavior |
|---|---|---|
| `init [--name <proj>]` | Creates `.melio/` with `state.json`, `STATE.md`, `findings.jsonl`, `FINDINGS.md`, `registry.json`, `RESULTS.md`, `policy.json`, `LESSONS.md`, `specs/`, `plans/`. | Idempotent; refuses to clobber existing data unless `--force`. |
| `state show` / `state set ...` / `state job-add` / `state job-done` | Reads/updates state and re-renders `STATE.md` (≤80 lines) with system clock. | Rejects invalid stage/scope enum values. |
| `finding add ...` | Appends dated entry to `findings.jsonl`, auto-fills system clock + git SHA + active `eval_hash`, re-renders continuous dated `FINDINGS.md`. | Fails if `--status verified\|supported` and `--evidence` is missing or empty. |
| `finding retract <ID> --reason ... --evidence ...` | Appends continuous retraction entry (`R-NNN`) under today's date and strikes through `<ID>` under its original date. | Fails if `<ID>` does not exist or is already retracted. |
| `finding list [--status ...] [--since YYYY-MM-DD]` | Prints filtered findings summary for quick inspection. | Returns empty list cleanly if none match. |
| `dataset register <name> --role train\|dev\|test --path <p>` | Registers dataset role + lineage hash (directory/file manifest hash). | Rejects invalid roles; warns if path does not exist. |
| `dataset overlap <train_name> <eval_name> [--key-file-a ... --key-file-b ...]` | Computes exact line/ID/entity overlap between train and eval sets (from text/CSV/JSONL or directory filenames) and stores audit in `registry.json`. | Exits 0 and prints overlap count + percentage; tags runs automatically. |
| `metric register <id> --impl <path> --direction min\|max [--floor ...] [--ceiling ...] [--ref-name ... --ref-expected ... --ref-reproduced ...]` | Registers metric metadata and reference bounds. | Rejects invalid direction. |
| `eval-hash compute --metric <id> --config <json_or_file> [--lock]` | Canonicalizes JSON config + current `git_sha` + `metric_id` into a deterministic 12-char SHA-256 hash; if `--lock`, updates `STATE.md` and marks prior picks for that metric `stale`. | Fails if config JSON is malformed. |
| `run name --baseline <json_or_file> --run <json_or_file> [--prefix <name>]` | Computes key-by-key config diff and generates a deterministic human-readable name (e.g., `Authors-res128-cfg1`) plus short hash suffix if needed. | Returns `<prefix>-baseline` when diff is empty. |
| `run score --run <name> --metric <id> --dataset <ds> --score <float> --evidence <path> [--eval-hash <h>] [--pick]` | Logs scored run to `registry.json` and re-renders `RESULTS.md`. | **Hard-fails** if `--pick` is passed on a `test`-role dataset, if metric/dataset is unregistered, or if `--evidence` is missing/empty. |
| `results render [--metric <id>] [--eval-hash <h>]` | Renders hash-isolated `RESULTS.md` (and prints summary). | Never mixes distinct `eval_hash`es into one table. |
| `verify-artifact <path> [--min-rows N] [--grid-rows R --grid-cols C]` | Programmatically checks artifact integrity:<br>• **PNG** (pure stdlib `zlib`+`struct` decoder; Pillow if installed): validates header/dimensions, detects completely uniform/blank horizontal strips or grid tiles.<br>• **CSV/TSV:** validates non-empty rows, consistent column count, checks for all-empty rows or NaN/Inf cells.<br>• **JSON/JSONL:** validates parseability & non-empty content. | Exits non-zero with exact failure diagnostics (e.g., `Blank tile detected at row 2, col 1`) so agent cannot send broken artifacts. |
| `eta <log_file> --done-regex <pat> --total <N> [--window <M>]` | Computes measured throughput from timestamped log lines (or file mtime + step progress) over the last `M` records and prints projected ETA + stated assumptions. | Exits non-zero with clear reason if fewer than 2 progress points exist. |
| `storage-map <path> [<path>...]` | Resolves all symlinks (`os.path.realpath`), detects broken symlinks, and reports real mount/drive free space (`shutil.disk_usage`). | Flags symlinked targets explicitly so `find`/move bugs are avoided. |
| `lesson add --text ... [--source <ID>]` / `lesson list` | Adds deduplicated lesson to `.melio/lessons.json` and renders `.melio/LESSONS.md` (capped at 30 active bullets). | Skips exact duplicates cleanly. |
| `hook <antigravity\|claude> <event>` | Dispatches lifecycle hooks using platform-specific stdin/stdout JSON envelopes. | Fails open (safe allow / empty output) on unexpected malformed hook input, except explicit policy denials. |

---

## 6. Dual-Platform Hook Contracts

Both hook configs call the cross-platform polyglot launcher `hooks/run-melio.cmd` (which resolves `python`/`py -3` on Windows and `python3`/`python` on Unix) to invoke `scripts/melio.py hook <platform> <event>`:

### 6.1 Antigravity (`plugin.json` + root `hooks.json`)
- **`SessionStart`:** Reads `workspacePaths[0]` from stdin; outputs `{"injectSteps": [{"systemMessage": {"systemMessage": "<compass + STATE.md + LESSONS.md + recent findings digest>"}}]}`.
- **`PreToolUse`** (`matcher: "run_command"`): Reads `toolCall.args.CommandLine`; runs `policy.evaluate_command(...)`; outputs:
  - `{"decision": "allow"}` (silent pass-through when allowed or no `.melio/` exists)
  - `{"decision": "deny", "reason": "[MeLio safety] ..."}`
  - `{"decision": "ask", "reason": "[MeLio protocol] ..."}`
- **`Stop`:** Reads `workspacePaths[0]` and `terminationReason`; if `.melio/` exists, `terminationReason == "NO_TOOL_CALL"`, `STATE.md` appears stale relative to `.melio/findings.jsonl` or recent run artifacts, and no nudge has been issued for the current `STATE.md` mtime (recorded in `.melio/.stop_nudge_stamp` to guarantee at most 1 nudge), outputs `{"decision": "continue", "reason": "[MeLio] Update .melio/STATE.md via melio.py state set before finishing."}`; otherwise `{}`.

### 6.2 Claude Code (`.claude-plugin/plugin.json` + `hooks/hooks.json`)
- **`SessionStart`** (`matcher: "startup|clear|compact"`): Outputs `{"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "<compass + STATE.md + LESSONS.md + recent findings digest>"}}`.
- **`PreCompact`:** Writes `.melio/.compact_snapshot.json` (timestamp, git HEAD, active stage, active spec/plan, dirty git status) if `.melio/` exists, and emits `{"hookSpecificOutput": {"hookEventName": "PreCompact", "additionalContext": "[MeLio] Pre-compaction snapshot saved. Ensure .melio/STATE.md reflects current progress."}}`.
- **`PreToolUse`** (`matcher: "Bash"`): Reads `tool_input.command`; runs the exact same `policy.evaluate_command(...)`; translates result to Claude Code's `PreToolUse` format (`permissionDecision: "allow" | "deny" | "ask"` + `permissionDecisionReason`).

### 6.3 Policy Evaluation Rules (`melio_core/policy.py`)
1. **No `.melio/` in workspace →** immediately return `allow` (never interferes with non-MeLio projects).
2. **`rm_protected` (default `deny`):** Detects `rm` / `Remove-Item` / `del` targeting any path whose `os.path.realpath` matches or is inside a `protected_paths` entry.
3. **`non_pid_kill` (default `deny` when `pid_only_kill: true`):** Detects `killall`, `pkill`, or `Stop-Process -Name`.
4. **`disallowed_gpu` (default `deny` when `allowed_gpus` is set):** Parses `CUDA_VISIBLE_DEVICES=...` (or `--gpus` / `--gpu-ids`) and denies if any requested GPU index is not in `allowed_gpus`.
5. **`test_set_access` (default `ask`):** Checks whether the command references any registered `test`-role dataset path or name while `STATE.md` stage is not `audit`.
6. **`train_without_spec` (default `ask`):** Matches `train_command_patterns`; triggers if `STATE.md` has neither an `active_spec` nor an `active_hypotheses` entry, OR if `stage == "dissect"` and fewer than 3 diagnostic rungs are logged for the active investigation.

---

## 7. Plugin Verification & Testing Plan

All tests run with zero external dependencies via:
```bash
python -m unittest discover -s tests -v
```

Coverage matrix:
1. **`test_state_and_init.py`**: Idempotent `init`, state transitions, ≤80-line cap enforcement, job add/done tracking.
2. **`test_findings.py`**: Continuous dated `FINDINGS.md` grouping across multiple dates, monotonic IDs, evidence-file validation rejecting missing/empty files for `verified`, retraction striking through original dated entry + appending continuous `R-NNN` entry under the new date.
3. **`test_registry_and_results.py`**: Dataset role registration, metric registration with floor/ceiling/reference, deterministic `eval_hash` computation, stale-pick auto-invalidation on hash change, hard block on `test`-set `pick`, hash-isolated `RESULTS.md` rendering.
4. **`test_naming_and_overlap.py`**: Config-diff run name generation (baseline vs. modified nested configs), train/eval overlap calculation for text/CSV/JSONL/filenames.
5. **`test_artifacts_and_ops.py`**: Pure-stdlib PNG blank-strip/tile detection (generated synthetic PNGs: valid vs. blank row), CSV empty/NaN detection, JSON validation, log-throughput ETA calculation, symlink-resolving `storage-map`.
6. **`test_hooks_antigravity.py`**: End-to-end subprocess tests for Antigravity `SessionStart`, `PreToolUse` (`allow`/`deny`/`ask` across all 5 policy rules + silent pass-through outside `.melio/`), and one-shot `Stop` nudge.
7. **`test_hooks_claude.py`**: End-to-end subprocess tests for Claude Code `SessionStart` (`startup|clear|compact`), `PreCompact` snapshot creation, and `PreToolUse` (`Bash`) envelopes.
8. **`test_plugin_integrity.py`**: Validates `plugin.json`, `hooks.json`, `.claude-plugin/plugin.json`, `hooks/hooks.json`, `rules/AGENTS.md`, and checks all 8 `SKILL.md` files + 4 `dissect/references/*.md` files for valid frontmatter, Iron Laws, Hard Gates, and Rationalization Tables.

---

## 8. Out of Scope for V1 (Explicitly Deferred to V2)
- Persistent background GPU watcher daemon with heartbeat monitoring.
- Automated multi-GPU deadline-aware job scheduler / auto-migration across cards.
- External experiment tracker sync adapters (W&B / MLflow).
