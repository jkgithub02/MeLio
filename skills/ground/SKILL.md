---
name: ground
description: Beginning 2 — Data and lineage audit, metric calibration (floor/ceiling/reference/sensitivity), baseline-protocol diff, locked eval_hash, simple working baseline with negative controls, and approved spec contract.
---

# Ground — Data, Evaluator & Baseline Contract

`ground` implements Karpathy's *"become one with the data"* discipline and John Schulman's *working baseline + negative controls* rule before any complexity is added. Every comparison later in the project is only as trustworthy as the data lineage, metric calibration, and `eval_hash` locked here.

## Iron Law

**NO COMPLEX MODELING, TRAINING SCALING, OR BASELINE CLAIMS BEFORE DATA LINEAGE, METRIC CALIBRATION, `eval_hash`, AND A WORKING SIMPLE BASELINE ARE VERIFIED AND APPROVED.**

<HARD-GATE>
You MUST NOT advance to `blueprint` or full-scale `iterate` until ALL FIVE grounding pillars are complete and recorded via `melio.py`:
1. Datasets registered with explicit roles (`train`, `dev`, `test`) and train/eval overlap audited via `melio.py dataset overlap`.
2. Metrics registered with implementation path, direction, **floor**, **ceiling**, **reproduced reference** (if comparing to prior work), and sensitivity check.
3. Baseline-protocol diff documented (every difference in data, tokenization/crops, preprocessing, decoding/sampler, steps, and metric code).
4. `eval_hash` computed and locked via `melio.py eval-hash compute --lock`.
5. Working simple baseline + cheap sanity/negative controls verified, spec saved to `.melio/specs/YYYY-MM-DD-<topic>-spec.md`, self-reviewed, and explicitly approved by the human.
</HARD-GATE>

## Step-by-Step Protocol

### 1. Become One With the Data & Audit Lineage
1. Inspect raw samples directly (distribution, class/length balance, missing values, formatting artifacts, corrupt files, symlinked storage via `melio.py storage-map`).
2. Register every split with an explicit role (`train`, `dev`, or `test`)—`test` is frozen for final `audit` only:
   ```bash
   python scripts/melio.py dataset register <train_name> --role train --path <train_path>
   python scripts/melio.py dataset register <dev_name> --role dev --path <dev_path>
   python scripts/melio.py dataset register <test_name> --role test --path <test_path>
   ```
3. Check for entity, ID, text, or filename leakage between train and every eval split:
   ```bash
   python scripts/melio.py dataset overlap <train_name> <dev_name>
   python scripts/melio.py dataset overlap <train_name> <test_name>
   ```
   (Pass `--key-file-a` and `--key-file-b` when IDs/entities live in explicit manifest files.)
   If overlap > 0, decide with the human whether to deduplicate splits or label affected runs as contaminated before proceeding.

### 2. Calibrate the Evaluator (Never Trust an Uncalibrated Metric)
Before trusting any score delta, establish the ruler itself:
1. **Numeric bounds (`--floor` and `--ceiling`):** Always register `--floor` as the **numeric lower bound** and `--ceiling` as the **numeric upper bound** according to `--direction`:
   - **`min`-is-better** (e.g., loss, FID, HWD, RMSE): `--floor` = **positive control** (real-vs-real / ground-truth bound), `--ceiling` = **negative control** (random, constant, zero-input, or wrong-pair predictions).
   - **`max`-is-better** (e.g., accuracy, F1, pass@1): `--floor` = **negative control** (random, majority-class, or unconditioned predictions), `--ceiling` = **positive control** (oracle, human, or ground-truth bound).
2. **Reference reproduction:** If comparing against a paper, vendor model, or prior run, reproduce its score on your exact evaluator first. If it does not match, stop and diff the protocol.
3. **Sensitivity check:** Perturb one known attribute slightly (e.g., blur, stroke thickness, prompt verbosity, label noise) and verify the metric responds in the expected direction and magnitude.
4. Register the metric:
   ```bash
   python scripts/melio.py metric register <metric_id> \
     --impl <path/to/eval_script.py> \
     --direction <min|max> \
     --floor <val> \
     --ceiling <val> \
     --ref-name "<baseline_name>" \
     --ref-expected <val> \
     --ref-reproduced <val> \
     --sensitivity-notes "<observed sensitivity behavior>"
   ```

### 3. Record Baseline-Protocol Diff & Lock `eval_hash`
1. Write down a side-by-side **baseline-protocol diff** comparing your setup against any external or historical baseline across: dataset split, preprocessing/normalization, resolution/context length, tokenization/crop, sampler/decoding parameters, guidance/temperature, step count, post-processing, and metric implementation version.
2. Put the canonical evaluation configuration in a JSON file (or inline JSON) and lock its hash:
   ```bash
   python scripts/melio.py eval-hash compute \
     --metric <metric_id> \
     --config <eval_config.json> \
     --lock
   ```
   Note: Locking a new `eval_hash` automatically updates `STATE.md` and marks prior picks under older hashes for that metric as `[STALE]`.

### 4. Verify Working Simple Baseline & Negative Controls
Before adding bells and whistles, prove the end-to-end skeleton is alive and honest:
- **End-to-end smoke run:** Simplest viable baseline (heuristic, off-the-shelf prompt, frozen linear probe, or small model) runs from raw input to logged `dev` score.
- **Init / zero-step check:** Initial loss matches theoretical chance (e.g., $-\ln(1/K)$ for $K$-class classification) or unconditioned baseline matches the expected negative-control bound.
- **1-batch / tiny-slice overfit:** Confirm the model/pipeline can memorize a tiny slice (`1` batch or `8–16` examples) cleanly, proving gradients, targets, and masks flow.
- **Negative control (zero / shuffled / mismatched input):** Destroy the signal (zero conditioning, shuffled labels, empty retrieved context) and confirm performance collapses to the negative-control bound (`--ceiling` for `min`, `--floor` for `max`)—catching silent shortcuts or label leakage.
- **Train/eval input parity:** Assert that identical samples pass through identical normalization, tokenization, channel order, and dtype in both train and eval code paths.

Log the verified baseline score on `dev` with disk evidence:
```bash
python scripts/melio.py run score \
  --run "<baseline_run_name>" \
  --metric <metric_id> \
  --dataset <dev_name> \
  --score <val> \
  --evidence <path/to/eval_output.json>
```

### 5. Write Spec Contract, Self-Review & Obtain Approval
1. Save the grounding contract to `.melio/specs/YYYY-MM-DD-<topic>-spec.md` containing:
   - Goal, scope, and approved competing hypotheses (`H-NNN` IDs).
   - Registered datasets, roles, lineage hashes, and overlap audit results.
   - Metric definition, floor/ceiling/reference calibration, sensitivity notes, and locked `eval_hash`.
   - Baseline-protocol diff table and verified simple baseline + control results (with file paths).
   - Variable roles (scientific / nuisance / fixed), success criteria, compute budget, and stop/abort rules.
2. **Inline self-review:** Re-read the spec to confirm zero placeholders (`TBD`, `TODO`, `???`), zero contradictions, and every number backed by a real disk path.
3. Record the spec path in `STATE.md` and wait for **explicit human approval** before entering `blueprint`.

## Rationalization Table

| Excuse | Reality |
|---|---|
| "The dataset comes from a standard benchmark, so overlap checking isn't needed." | Standard splits frequently contain duplicate entities, writers, prompts, or near-duplicate frames across splits. `melio.py dataset overlap` takes seconds. |
| "Everyone uses this metric, so we don't need floor/ceiling/sensitivity checks." | Wrapper bugs, resizing defaults, tokenizer mismatches, and range shifts routinely invert or flatten standard metrics. Calibrate the ruler first. |
| "We can compare our score directly against the number in the paper table." | Protocol differences (crop, prompt wrapper, sampler, metric library version) routinely outweigh real modeling gains. Reproduce or diff the protocol first. |
| "Let's skip the 1-batch overfit and negative control—our training script worked last month." | Silent mask, shape, or preprocessing regressions waste days of compute. Negative controls catch label leaks and dead conditioning in minutes. |
| "We'll lock `eval_hash` after we tune the evaluation script." | Changing eval mid-stream silently corrupts leaderboards. Lock `eval_hash` now; if eval must change later, recomputing `--lock` marks old picks `[STALE]` cleanly. |

## State Transition

- While grounding:
  ```bash
  python scripts/melio.py state set \
    --stage ground \
    --spec .melio/specs/YYYY-MM-DD-<topic>-spec.md \
    --next "Complete grounding checks and get human approval on spec."
  ```
- After human approves the spec:
  - For **Campaign**: advance to `blueprint`:
    ```bash
    python scripts/melio.py state set \
      --stage blueprint \
      --spec .melio/specs/YYYY-MM-DD-<topic>-spec.md \
      --next "Draft placeholder-free execution plan from approved spec."
    ```
  - For **Study**: advance to `iterate`:
    ```bash
    python scripts/melio.py state set \
      --stage iterate \
      --spec .melio/specs/YYYY-MM-DD-<topic>-spec.md \
      --next "Run first single-variable intervention under locked eval_hash."
    ```
