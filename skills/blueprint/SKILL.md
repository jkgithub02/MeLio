---
name: blueprint
description: Beginning 3 — Translate an approved grounding spec into a concrete, placeholder-free execution worklist with exact files, diagnostic probes, single-variable runs, compute budgets, and stop criteria.
---

# Blueprint — Concrete Worklist & Verification Design

`blueprint` turns an approved `.melio/specs/YYYY-MM-DD-<topic>-spec.md` into an unambiguous, step-by-step experimental and engineering plan stored in `.melio/plans/YYYY-MM-DD-<topic>-plan.md`. Every step maps directly to a hypothesis, a cheap pre-flight control, a single-variable intervention, or a verification command—so execution in `iterate` never improvises or drifts.

## Iron Law

**EVERY REQUIREMENT IN THE APPROVED SPEC MUST MAP TO A CONCRETE, EXECUTABLE STEP WITH ZERO PLACEHOLDERS (`TBD`, `TODO`, OR HAND-WAVED VALIDATION).**

<HARD-GATE>
Do NOT enter `iterate` for a **Campaign** until `.melio/plans/YYYY-MM-DD-<topic>-plan.md` exists, contains zero placeholders, passes inline self-review against the approved spec, and has been reviewed/approved by the human.
Every experimental step in the blueprint MUST specify:
1. Exact files/configs to touch and deterministic run naming via `melio.py run name`.
2. Which single scientific variable changes and which hypothesis (`H-NNN`) it tests.
3. Cheap pre-flight probe/control before spending full compute.
4. Exact verification command, expected intermediate stats, compute budget, and explicit stop/abort criteria.
</HARD-GATE>

## Step-by-Step Protocol

### 1. Re-Read the Approved Spec & Locked State
```bash
python scripts/melio.py state show
```
Read the full `.melio/specs/YYYY-MM-DD-<topic>-spec.md` and `.melio/LESSONS.md`. Confirm `locked_eval_hash` is populated and every dataset/metric is registered.

### 2. Design Bite-Sized, Single-Variable Tasks
Break the campaign into ordered tasks where each task is small enough to execute, verify, and log cleanly (and delegate cleanly to a fresh subagent if noisy):
1. **Infrastructure / pipeline changes first** (with unit/parity probes proving zero unintended drift on the baseline before testing any new idea).
2. **Cheapest discriminating tests first** (Platt's *Strong Inference*): run the fastest probe or ablation that can falsify a competing hypothesis before launching expensive multi-hour runs.
3. **One scientific variable per run:** Never bundle two untested ideas into one run. Pre-compute deterministic run names from baseline vs. run config JSONs:
   ```bash
   python scripts/melio.py run name \
     --baseline configs/baseline.json \
     --run configs/exp_lr1e4.json \
     --prefix Base
   ```
4. **Nuisance-variable fairness plan:** If a scientific change shifts an optimal nuisance knob (e.g., learning rate, decoding temperature), specify the bounded `dev`-only sweep grid and budget up front.
5. **Backward ablation slot:** For multi-component campaigns, include an explicit end-of-campaign ablation task so every added component must later earn its keep in `audit`.

### 3. Specify Concrete Verification, Budgets & Stop Criteria
For each task in `.melio/plans/YYYY-MM-DD-<topic>-plan.md`, include:
- **Hypothesis & Variable:** `H-NNN`, exact scientific variable changed, fixed variables confirmed unchanged.
- **Files / Configs:** Exact paths to create or modify.
- **Pre-Flight Check:** Exact fast command (parity check, 1-batch overfit, dry-run eval, or `storage-map` disk check).
- **Execution Command:** Exact runnable CLI command (respecting `.melio/policy.json` GPU limits and `dev`-only evaluation).
- **Intermediate Confound Checks:** Specific intermediate stats to compare against baseline (e.g., grad norms, loss breakdown, token length, output brightness/stroke width, retrieval recall@k, calibration error).
- **Budget & Stop / Abort Rule:** Wall-clock/GPU/API budget, measured ETA check via `melio.py eta`, and explicit early-abort condition (e.g., NaN, loss > baseline by X% at 20% budget, or control failure).
- **Logging Command:** Exact `melio.py finding add` / `melio.py run score` invocation to record evidence on disk.

### 4. Inline Self-Review Against Spec
Verify before presenting to the human:
- [ ] Every hypothesis (`H-NNN`) and requirement in the spec has at least one task.
- [ ] Zero `TBD`, `TODO`, "tune as needed", or "check results" placeholders.
- [ ] Every eval step uses `dev` (never `test`, which is reserved for `audit`).
- [ ] All referenced dataset names, metric IDs, and `locked_eval_hash` match `.melio/registry.json`.
- [ ] Storage paths and free space checked if writing large checkpoints/artifacts (`python scripts/melio.py storage-map <paths>`).

### 5. Register Plan & Request Approval
Write `.melio/plans/YYYY-MM-DD-<topic>-plan.md`, update `STATE.md`, and wait for explicit human approval before executing.

## Rationalization Table

| Excuse | Reality |
|---|---|
| "Research is exploratory—you can't plan exact runs ahead of time." | You don't plan the final answer; you plan the next discriminating experiments, controls, and stop rules. When results arrive, update the plan explicitly instead of improvising blindly. |
| "Writing exact verification commands and confound checks takes too long." | Vague plans produce unverified runs and ambiguous numbers that take 10x longer to untangle later. |
| "I'll just put `TODO: pick best hyperparameters` and figure it out during training." | Unbounded tuning grids turn into p-hacking on `dev` and runaway compute. Bound nuisance sweeps up front. |
| "Let's test ideas A, B, and C together first; if it works, we'll ablate later." | If A+B+C fails, you learned nothing; if it wins, you risk keeping dead weight or masking regressions. Test one scientific variable at a time. |
| "We can skip deterministic run names and call runs `v2`, `new_fixed`, `final2`." | Ad-hoc codenames cause severe attribution errors after compaction. Use `melio.py run name` so every run name encodes its exact config diff. |

## State Transition

- Enter `blueprint`:
  ```bash
  python scripts/melio.py state set \
    --stage blueprint \
    --plan .melio/plans/YYYY-MM-DD-<topic>-plan.md \
    --next "Review blueprint with human before starting iterate."
  ```
- After human approval of the blueprint:
  ```bash
  python scripts/melio.py state set \
    --stage iterate \
    --plan .melio/plans/YYYY-MM-DD-<topic>-plan.md \
    --next "Execute Blueprint Task 1 and log evidence to FINDINGS.md."
  ```
