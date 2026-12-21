---
name: compass
description: Always-on orientation and anti-amnesia router for MeLio. Use at session start and before any AI/ML research, data, modeling, evaluation, prompting, or debugging action to load disk state and route to the right workflow skill.
---

# Compass — Orientation & Anti-Amnesia Router

`compass` anchors every AI/ML session to disk-first state inside `.melio/` and routes work cleanly through the **Beginning -> Middle -> End** lifecycle or into **`dissect`** when something breaks or trails expectations.

> **CLI Note:** Commands across MeLio skills are shown as `python scripts/melio.py ...`. When MeLio is installed as an external plugin, invoke `<melio-plugin-root>/scripts/melio.py` (or `<melio-plugin-root>/hooks/run-melio.cmd`) with `--root <project_dir>` if not running from the project root.

## Iron Law

**NEVER ACT, CITE A METRIC OR TIMESTAMP FROM MEMORY, OR ASK RE-CONTEXTING QUESTIONS BEFORE READING `.melio/` DISK STATE AND SELECTING THE ACTIVE SKILL.**

<HARD-GATE>
Before modifying code, launching any run/eval, or proposing a direction on an AI/ML task:
1. Check whether `.melio/` exists in the workspace.
2. If `.melio/` exists, read `.melio/STATE.md`, `.melio/LESSONS.md`, and the tail of `.melio/FINDINGS.md` / `.melio/RESULTS.md` (do not rely on pre-compaction chat memory).
3. Select and announce the single active MeLio skill (`frame`, `ground`, `blueprint`, `iterate`, `dissect`, `audit`, or `distill`) before taking action.
</HARD-GATE>

## Step-by-Step Protocol

### 1. Decide Whether MeLio Applies
- **Non-ML software engineering** (e.g., UI layout, billing CRUD, infra docs) in a repo **without `.melio/`**: stand down silently and defer to standard software engineering workflows.
- **Any AI/ML work** (datasets, preprocessing, training, fine-tuning, RL, prompting/agents, RAG, evaluation harnesses, metrics, inference optimization, error analysis): activate MeLio.
- If `.melio/` does not yet exist in an AI/ML repo, initialize it once:
  ```bash
  python scripts/melio.py init --name "<project-name>"
  ```

### 2. Re-Hydrate From Disk (Zero Re-Contexting)
Read disk truth instead of asking the user to repeat earlier sessions:
```bash
python scripts/melio.py state show
python scripts/melio.py finding list
python scripts/melio.py lesson list
```
Inspect `.melio/RESULTS.md` before quoting any score, checkpoint leader, or `eval_hash`. Never invent timestamps, git SHAs, or metric deltas.

### 3. Route to the Exact Skill

| Situation / User Intent | Route To |
|---|---|
| New task, idea, question, or unclear scope | **`frame`** |
| Approved scope needs dataset/lineage audit, metric calibration, baseline, or spec contract | **`ground`** |
| Approved spec needs a concrete, placeholder-free execution worklist | **`blueprint`** |
| Executing an approved study contract or blueprint step-by-step | **`iterate`** |
| Crash, NaN/divergence, silent pipeline bug, unexpected behavior, or metric/quality gap | **`dissect`** |
| Ready to claim completion, pick a checkpoint/variant, touch `test`, or send plots/CSVs | **`audit`** |
| End of day/milestone synthesis, compute/retraction retro, or lesson promotion | **`distill`** |

If `STATE.md` already lists an active `stage`, `active_spec`, `active_plan`, or `running_jobs`, resume that stage unless the user explicitly pivots or a failure triggers **`dissect`**.

### 4. Enforce Workspace Hygiene
- Never delete files in `protected_paths`, never use `killall`/`pkill` (use explicit PIDs), and never touch disallowed GPUs (`.melio/policy.json`).
- Keep `STATE.md` fresh at every milestone via `python scripts/melio.py state set ...` and track background jobs via `state job-add` / `state job-done`.

## Rationalization Table

| Excuse | Reality |
|---|---|
| "I remember the baseline score and config from earlier in this chat." | Context compacts and drifts silently. Read `.melio/RESULTS.md` and `.melio/STATE.md` from disk every time. |
| "This is just a prompt / RAG / eval tweak, not a training script—MeLio doesn't apply." | Empirical AI/ML work fails the same way everywhere: uncalibrated metrics, data leaks, confounded edits, and forgotten retractions. |
| "Let me ask the user what we were doing last session." | `.melio/STATE.md` and `.melio/FINDINGS.md` already hold the answer. Read disk first; only ask genuinely open decisions. |
| "I'll just run a quick training job to see what happens before framing." | Unframed runs burn compute and produce uncomparable numbers. Route through `frame` (even a 5-minute **Probe** takes 30 seconds to frame). |
| "We already know why the score is low, skip `dissect` and tweak hyperparameters." | Guessing fixes for an unisolated cause compounds confounds. Any unexpected gap or failure enters `dissect` first. |

## State Transition

- Initialize workspace (first time only):
  ```bash
  python scripts/melio.py init --name "<project>"
  ```
- Route to the chosen skill and set `stage` accordingly inside that skill:
  ```bash
  python scripts/melio.py state set --stage frame --next "Classify scope and competing hypotheses with user."
  ```
