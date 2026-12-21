---
name: dissect
description: Middle 2 — 4-phase scientific debugging for broken ML pipelines, crashes/NaNs, silent bugs, and metric/quality gaps using boundary bisection, cheap-first controls (Rungs 0-8), single-variable falsification, and a 3-strikes architectural stop.
---

# Dissect — Systematic Debugging by Controls & Bisection

`dissect` applies empirical root-cause isolation to both **broken pipelines** (crashes, NaNs, divergence, shape/mask bugs, dead gradients, silent failures) and **metric/quality gaps** (underperforming baselines, visual/text degradation, mismatched scores). Instead of patching symptoms or launching speculative retraining, you bisect pipeline boundaries and run cheap falsifying controls first.

## Iron Law

**NO FIXES AND NO RETRAINING BEFORE ROOT-CAUSE ISOLATION.**

<HARD-GATE>
Do NOT edit model/training code to "try a fix" or launch a retraining run while in `dissect` until ALL FOUR conditions hold:
1. The failure is classified (*Crash/Instability*, *Silent Pipeline Bug*, or *Metric/Quality Gap*) and the **exact first diverging pipeline boundary** is observed with concrete numbers on disk.
2. At least **3 cheap diagnostic rungs/controls** are logged via `melio.py finding add --rung <rung_tag> ...` (note: `.melio/policy.json` enforces this before training commands run during `dissect`).
3. A single falsifiable root-cause hypothesis has been tested with a minimal probe and its intermediate stats diffed.
4. If **3 successive hypotheses fail** or merely shift the symptom elsewhere (**3-Strikes Rule**), STOP immediately and escalate to the human to question the framing, data, or architecture.
</HARD-GATE>

## Reference Probe Packs

Load only the reference pack relevant to the failure you are dissecting:
- [`references/controls-and-bisection.md`](references/controls-and-bisection.md) — Stage-by-stage boundary instrumentation template, 1-batch overfit, zero/shuffled negative controls, identity round-trip, oracle ground-truth substitution, and intermediate confound diff.
- [`references/protocol-and-parity.md`](references/protocol-and-parity.md) — Baseline-protocol diff matrix, train/eval input parity tests, and data-lineage overlap verification.
- [`references/metric-sensitivity.md`](references/metric-sensitivity.md) — Controlled one-attribute perturbation probe, floor/ceiling calibration, and Andrew Ng's failure-mode taxonomy & ceiling table.
- [`references/domain-adapters.md`](references/domain-adapters.md) — Targeted diagnostic cues for Vision/Generative, LLM/NLP/Agents, and Tabular/Time-Series/RL.

## Step-by-Step Protocol

### Phase 1 — Classify & Bisect Pipeline Boundaries
1. Enter `dissect` and reset the active investigation's rung tracker:
   ```bash
   python scripts/melio.py state set \
     --stage dissect \
     --clear-rungs \
     --next "Phase 1: classify failure and instrument pipeline boundaries."
   ```
2. **Classify the failure mode:**
   - **Crash / Instability:** Exception, OOM, NaN/Inf loss or gradients, exploding norms, deadlocks.
   - **Silent Pipeline Bug:** Runs cleanly without error, yet outputs garbage, ignores conditioning, misaligns labels/masks, or leaks preprocessing differences.
   - **Metric / Quality Gap:** Pipeline works, yet `dev` score or qualitative output trails baseline or expectations.
3. **Instrument every stage boundary** on a tiny fixed probe batch (`1–8` samples) and save stats to disk (`logs/dissect_boundaries.json`):
   `raw data -> preprocess -> dataloader/collator -> encoder/tokenizer -> forward/logits -> loss/grads -> postprocess/decoder -> metric`
   At each boundary, log shape, dtype, finite check (`NaN`/`Inf`), min/max/mean/std, and sample-level alignment (IDs/masks). Locate the **exact first boundary** where actual diverges from expected.
4. Log the boundary observation:
   ```bash
   python scripts/melio.py finding add \
     --kind finding \
     --status verified \
     --rung "P1-boundary-bisect" \
     --claim "First divergence at <stage>: expected <X>, observed <Y>." \
     --evidence logs/dissect_boundaries.json \
     --cmd "<exact probe command>"
   ```

### Phase 2 — Controlled Isolation (Cheap-First Ladder)
Run cheap, minutes-long controls **before** touching hyperparameters or retraining. Log each completed rung with `--rung <tag>` so `STATE.md` tracks isolation progress.

**For Crash / Instability / Silent Pipeline Bugs** (see `references/controls-and-bisection.md` & `references/protocol-and-parity.md`):
- **Control A (`C-1batch-overfit`):** Overfit 1 tiny batch (`1–8` samples) with dropout/augmentation off. Failure proves a code/loss/grad/label bug, not data scale or capacity.
- **Control B (`C-neg-control`):** Zero or shuffle inputs/conditioning/labels. If score does not collapse to floor, you have a shortcut, leakage, or dead conditioning path.
- **Control C (`C-identity-roundtrip`):** Round-trip encode -> decode (VAE, tokenizer, serializer, crop/resize) on ground truth and measure reconstruction error.
- **Control D (`C-parity`):** Run identical raw samples through train and eval preprocessing paths and assert exact tensor/token parity.
- **Control E (`C-replay-diff`):** Compare git diff and full resolved config against the last known-good run.
- **Control F (`C-loss-audit`):** Audit every loss term's target tensor/module (input/encoder vs. output) and weighted share of total loss over training logs before blaming architecture.

**For Metric / Quality Gaps — Cheap-First Rungs 0–8** (see `references/protocol-and-parity.md` & `references/metric-sensitivity.md`):
- **`R0-baseline-repro`:** Reproduce the external/reference baseline on your exact evaluator.
- **`R1-protocol-diff`:** Diff every protocol knob (split, crop/tokenization, resolution/context, sampler/decoding, guidance/temp, steps, metric version) and fill the cited "How the Baseline Does It" fact table before blaming architecture.
- **`R2-metric-sensitivity`:** Perturb one known attribute on clean samples to verify the metric measures what you think it measures.
- **`R3-floor-ceiling`:** Measure floor (random/unconditioned) and ceiling (GT/oracle) under the exact `eval_hash`.
- **`R4-stage-stats`:** Compare intermediate activation/output statistics between baseline and candidate across all stages.
- **`R5-train-eval-parity`:** Verify identical preprocessing, normalization, padding, masking, **and spatial/positional placement** (margins, content start/end offsets, scale/position distributions) between training and inference.
- **`R6-inference-sweep`:** Bounded `dev`-only inference/decoding sweep (CFG, steps, temperature, top-p, threshold) before retraining anything.
- **`R7-oracle-sub`:** **Oracle substitution**—swap ground truth into one module at a time (e.g., GT retriever, GT encoder/latent, GT mask, GT router) to measure exact bottleneck ownership.
- **`R8-error-repr`:** Categorize 20–100 `dev` failures into an error-analysis ceiling table and inspect representation/embedding geometry.

### Phase 3 — Single-Variable Falsification & Confound Diff
1. Formulate **one** concrete root-cause hypothesis and log it:
   ```bash
   python scripts/melio.py finding add \
     --kind hypothesis \
     --status open \
     --claim "Root cause: <exact mechanism at stage X>; fixing <single var> will change <intermediate stat> and <metric>."
   ```
2. Design the smallest experiment that can **falsify** that hypothesis (minutes, not hours).
3. Diff both the target metric and intermediate stats against the broken baseline, then record the verdict (`supported`, `rejected`, or `confounded`):
   ```bash
   python scripts/melio.py finding add \
     --kind finding \
     --status <supported|rejected|confounded> \
     --hypothesis <H-NNN> \
     --rung "<rung_tag>" \
     --claim "<observed outcome and intermediate stat diff>" \
     --evidence logs/<probe_output>.json \
     --cmd "<exact probe command>"
   ```

### Phase 4 — Minimal Source Fix, Regression Guard & 3-Strikes Stop
1. **Fix at the originating stage** (never apply downstream band-aids like clipping symptoms after an upstream normalization bug).
2. **Add a cheap regression probe/test** that fails before the fix and passes after (e.g., parity assertion, mask shape test, control check).
3. **Verify before claiming resolved:** Route through **`audit`** (or return to **`iterate`** once the verified fix unblocks the blueprint).
4. **3-Strikes Architectural Stop:** If **3 consecutive hypotheses** are `rejected`, `confounded`, or merely push the failure to another symptom:
   - **STOP proposing patches.**
   - Summarize the 3 falsified hypotheses with their `FINDINGS.md` IDs and evidence paths.
   - Escalate to the human to re-examine problem framing (`frame`), data/metric validity (`ground`), or model architecture.

## Rationalization Table

| Excuse | Reality |
|---|---|
| "I see the bug already—let me patch it and retrain right now to save time." | Unverified "obvious" fixes are wrong more often than right and burn hours of GPU/API time. Isolate the first diverging boundary first. |
| "Training loss looks noisy, let's just lower the learning rate and add gradient clipping." | Lowering LR masks upstream NaN, mask, or normalization bugs and slows convergence without fixing the cause. Bisect the forward/backward boundary first. |
| "It's probably a data size issue; let's train for 3x more epochs." | If a model fails 1-batch overfit, train/eval parity, or oracle substitution, 10x more epochs will only burn 10x more compute. Run cheap controls first. |
| "We already tried two fixes and both failed, let me try a third tweak combining both." | Stacking failed guesses hides root causes. After 3 failed hypotheses, invoke the 3-Strikes Stop and step back with the human. |
| "Let's skip the protocol diff—our eval script is basically the same as the paper's." | "Basically the same" hides resizing, tokenizer, guidance, and preprocessing gaps that exceed real modeling gains. Diff every knob explicitly. |

## State Transition

- Enter `dissect`:
  ```bash
  python scripts/melio.py state set --stage dissect --clear-rungs --next "Classify failure and run Phase 1 boundary bisection."
  ```
- After verified source fix + regression probe:
  - Return to **`iterate`** (if resuming an active blueprint/study):
    ```bash
    python scripts/melio.py state set --stage iterate --clear-rungs --next "Resume blueprint after verified dissect fix."
    ```
  - Or advance to **`audit`** (if verifying final fix/claim):
    ```bash
    python scripts/melio.py state set --stage audit --next "Verify dissect fix and regression probe under 6-point gate."
    ```
- On 3-Strikes escalation -> **`frame`** or **`ground`** with human decision:
  ```bash
  python scripts/melio.py state set --stage frame --add-decision "3-strikes reached in dissect; reconsider framing/data/architecture." --next "Review 3 falsified hypotheses with human."
  ```
