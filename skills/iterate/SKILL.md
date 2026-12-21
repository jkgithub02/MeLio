---
name: iterate
description: Middle 1 — Disciplined task-by-task experiment execution, subagent log isolation, Andrew Ng error-analysis ceiling sizing, single-variable runs with intermediate confound diffs, and continuous dated lab logging.
---

# Iterate — Disciplined Execution & Continuous Lab Logbook

`iterate` executes an approved **Probe**, **Study**, or **Blueprint** step-by-step without drifting into unlogged trial-and-error. Every iteration changes one scientific variable, checks intermediate pipeline statistics for confounds, isolates noisy stdout/logs away from the main reasoning context, and writes dated evidence immediately to `.melio/FINDINGS.md` and `.melio/RESULTS.md`.

## Iron Law

**ONE SCIENTIFIC VARIABLE AT A TIME; NEVER MIX `eval_hash`es; NEVER POLLUTE MAIN CONTEXT WITH RAW LOG DUMPS OR LEAVE AN OUTCOME UNLOGGED.**

<HARD-GATE>
Before executing any run or code edit in `iterate`:
1. Confirm `STATE.md` has an approved contract (`active_spec`, `active_plan`, or approved `active_hypotheses`) and a `locked_eval_hash` (for any scored comparison).
2. Name every experiment run deterministically via `melio.py run name` (no ad-hoc `v2`/`fixed` codenames).
3. Evaluate strictly on `dev` (never `test`, which is reserved for `audit`).
4. After every run, diff **intermediate pipeline statistics** against baseline AND record the outcome immediately via `melio.py finding add` / `melio.py run score` and `melio.py state set`.
5. If a run crashes, diverges, produces unexpected behavior, or trails expectations without an obvious cause: **STOP iterating and transition immediately to `dissect`.**
</HARD-GATE>

## Step-by-Step Protocol

### 1. Load Active Contract & Check Workspace Health
```bash
python scripts/melio.py state show
python scripts/melio.py storage-map .
```
Read the current step in `.melio/plans/YYYY-MM-DD-<topic>-plan.md` (for a **Campaign**) or the approved contract in `.melio/specs/` / `FINDINGS.md` (for a **Study** / **Probe**). Check `.melio/LESSONS.md` for project rules before touching code or launching jobs.

### 2. Isolate Noisy Probes & Log Inspection
Keep the main session context clean for scientific reasoning:
- Delegate noisy log parsing, multi-file probes, dataset slicing, and bounded implementation subtasks to fresh subagents whenever supported, requesting a concise summary plus exact disk paths for raw logs and artifacts.
- Never paste hundreds of lines of raw training logs into the main conversation—save logs to disk (`logs/<run_name>.log`) and cite file paths as `--evidence`.

### 3. Execute One Single-Variable Intervention
1. **Generate the deterministic run name** from config diff against the baseline:
   ```bash
   python scripts/melio.py run name \
     --baseline configs/baseline.json \
     --run configs/exp.json \
     --prefix Base
   ```
2. **Run cheap pre-flight checks** from the blueprint (train/eval parity, smoke batch, or disk space check) before committing long compute.
3. **Track background jobs & compute real ETAs** (never guess completion times):
   ```bash
   python scripts/melio.py state job-add \
     --id "<run_name>" \
     --pid <PID> \
     --gpus "<gpu_ids>" \
     --cmd "<exact command>"

   python scripts/melio.py eta logs/<run_name>.log \
     --done-regex "step=(\d+)" \
     --total <total_steps> \
     --window 10
   ```
   When the job exits, close it cleanly:
   ```bash
   python scripts/melio.py state job-done --id "<run_name>"
   ```
4. **Enforce stop/abort rules:** If early indicators trigger the blueprint's abort condition (NaN, worse than baseline past budget gate, failed control), terminate by **explicit PID** (`kill <PID>`) and route to `dissect`.

### 4. Check Intermediate Confounds & Record Evidence Immediately
Do not look only at the headline metric. Compare intermediate statistics against the baseline (e.g., loss components, grad norms, output length/verbosity, ink/brightness/stroke thickness, retrieval recall@k, latency, rejection rate):
- If the headline score improved **only** because an unintended intermediate shifted (e.g., shorter outputs gaming a length-biased metric, or darker ink hiding artifacts), mark the finding `--status confounded` instead of `supported`.
- If a prior finding turns out to be wrong or invalidated by a bug, retract it explicitly instead of quietly rewriting history:
  ```bash
  python scripts/melio.py finding retract F-001 \
    --reason "Eval wrapper silently resized inputs to 64px; rerun under corrected eval_hash." \
    --evidence logs/retraction_check.json
  ```
- Log the scored `dev` run and continuous dated finding right away:
  ```bash
  python scripts/melio.py run score \
    --run "<run_name>" \
    --metric <metric_id> \
    --dataset <dev_name> \
    --score <float> \
    --evidence logs/<run_name>_dev.json \
    --baseline "<baseline_run_name>" \
    --config-diff "<key=val>"

  python scripts/melio.py finding add \
    --kind finding \
    --status <supported|rejected|confounded|verified> \
    --hypothesis <H-NNN> \
    --claim "<concise claim including intermediate stat diff>" \
    --evidence logs/<run_name>_dev.json \
    --cmd "<exact eval command>"
  ```
  (Note: `--status verified` and `--status supported` require a non-empty file at `--evidence`.)

### 5. Prioritize the Next Iteration via Andrew Ng's Error-Analysis Ceiling
Before proposing a new idea after a completed batch of runs, inspect **20–100 actual failure cases** on `dev` rather than guessing:
1. Categorize every error into concrete failure buckets (e.g., label noise, truncation, domain mismatch, conditioning bleed, reasoning slip, parser format error).
2. Count each bucket's share of total error to compute its **maximum possible gain (ceiling)** if fixed perfectly.
3. Invest the next single-variable intervention in the highest-ceiling, lowest-cost bucket—not the most fashionable architecture tweak.
4. If the error distribution reveals hidden complexity beyond the current scope, **ratchet scope upward** (`Probe -> Study -> Campaign`) and return to `frame` / `ground`.

### 6. Refresh `STATE.md` at Every Milestone
```bash
python scripts/melio.py state set \
  --stage iterate \
  --next "Run Blueprint Task N+1 or advance to audit once stop criteria are met."
```

## Rationalization Table

| Excuse | Reality |
|---|---|
| "While training runs, I'll also tweak the data augmentation and prompt template to speed things up." | Bundling changes destroys causal attribution. One scientific variable per run; everything else stays fixed. |
| "The `dev` score went up by +0.8, so the hypothesis is clearly confirmed—skip checking intermediate stats." | Confounds (verbosity shift, temperature drift, contrast/brightness shift, duplicate leakage) routinely fake gains. Diff intermediate stats every time. |
| "I'll log the findings at the end of the day after running five more experiments." | Compaction or crashes wipe unlogged context and corrupt timestamps. Log every run immediately via `melio.py finding add` and `melio.py run score`. |
| "I'll just eyeball the log and tell the user it will finish in ~2 hours." | Guessed ETAs are routinely off by 2–5x. Measure recent throughput with `melio.py eta` and state assumptions. |
| "The score dropped unexpectedly; let me bump the learning rate and try one more run before debugging." | Blind retries burn compute on unisolated bugs. Any crash, divergence, or unexplained gap transitions straight into `dissect`. |
| "Let me peek at the `test` split just to check if our `dev` gain generalizes." | Peeking turns `test` into a second `dev` set and invalidates final claims. Keep `test` untouched until `audit`. |

## State Transition

- While iterating:
  ```bash
  python scripts/melio.py state set --stage iterate --next "<exact next blueprint step>"
  ```
- On crash, divergence, silent bug, or unexplained metric gap -> **`dissect`**:
  ```bash
  python scripts/melio.py state set --stage dissect --clear-rungs --next "Classify failure and run Phase 1 boundary bisection."
  ```
- When ready to pick a winning variant, claim completion, evaluate `test`, or send artifacts -> **`audit`**:
  ```bash
  python scripts/melio.py state set --stage audit --next "Run 6-point evidence gate before claiming results."
  ```
