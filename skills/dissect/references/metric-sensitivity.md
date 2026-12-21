# Dissect Reference — Metric Sensitivity & Error-Analysis Ceiling

Use this pack during **`ground`**, **`iterate`**, and **`dissect` Rungs `R2`, `R3`, `R8`** to verify that your evaluation metric responds faithfully to real quality changes and to prioritize the highest-leverage failure modes.

## 1. Controlled One-Attribute Perturbation Probe (`R2-metric-sensitivity`)

Never assume a metric rewards what humans care about. Take a small clean `dev` slice (`20–50` ground-truth or baseline outputs) and apply **one controlled synthetic perturbation at a time**, scoring each variant under the locked `eval_hash`:

| Domain | Single-Attribute Perturbations to Test | What You Are Checking |
|---|---|---|
| **Vision / Generative** | Slight Gaussian blur, brightness/contrast shift (`±15%`), stroke thickening/thinning, slight shift/crop, JPEG compression, wrong style conditioning | Does the metric penalize real artifacts more than harmless contrast shifts? Or does darker ink/blur game the score? |
| **LLM / NLP / Agents** | Verbosity expansion (`+50%` filler words), formatting wrapper changes, synonym swap preserving correctness, subtle factual flip, empty/refusal response | Does the judge/metric reward verbosity or formatting over factual accuracy? Does a factual flip cause a sharp drop? |
| **Tabular / Time-Series / RL** | Constant majority-class prediction, 1-step lag (`y_hat[t] = y[t-1]`), slight calibration scaling, tail outlier corruption | Does the metric collapse on trivial persistence/majority baselines and reflect tail risk? |

**Action on surprise:** If a cosmetic perturbation (e.g., contrast shift or filler text) moves the metric as much as a major quality change, record that exact sensitivity warning in `metric register --sensitivity-notes "..."` and require an intermediate confound check on that attribute in every `iterate` and `audit` step.

## 2. Floor & Ceiling Calibration (`R3-floor-ceiling`)

Every score delta is meaningless without knowing the metric's dynamic range on your exact `dev` split. Register `--floor` as the **numeric lower bound** and `--ceiling` as the **numeric upper bound** for both optimization directions:
- **For `min`-is-better metrics** (e.g., loss, FID, HWD, RMSE):
  - `--floor`: **positive control** (real-vs-real / ground truth vs. ground truth on `dev`).
  - `--ceiling`: **negative control** (random, unconditioned, or wrong-pair baseline on `dev`).
  - **Headroom:** $|\text{Current} - \text{Floor}|$.
- **For `max`-is-better metrics** (e.g., accuracy, F1, pass@1):
  - `--floor`: **negative control** (random, majority-class, or unconditioned baseline on `dev`).
  - `--ceiling`: **positive control** (oracle, human, or ground-truth reference on `dev`).
  - **Headroom:** $|\text{Ceiling} - \text{Current}|$.

If remaining headroom is already within run-to-run noise or dataset label-noise rate, stop tuning models and audit labels/data instead.

Register calibrated bounds cleanly:
```bash
python scripts/melio.py metric register <metric_id> \
  --impl <path/to/eval.py> \
  --direction <min|max> \
  --floor <floor_val> \
  --ceiling <ceiling_val> \
  --sensitivity-notes "<key perturbation findings>"
```

## 3. Andrew Ng Error-Analysis Taxonomy & Ceiling Table (`R8-error-repr`)

Before designing the next modeling intervention (in `iterate` or `dissect` Rung 8), manually inspect **20–100 actual failure cases** from `dev` (worst-scoring samples or misclassifications) and tally a ceiling table:

| Failure Bucket | Concrete Example IDs | Count (`k / N`) | Share of Total Error | Max Metric Gain (Ceiling) | Root Stage Suspected |
|---|---|---|---|---|---|
| 1. Parser / post-process bug | `dev_014`, `dev_089` | 18 / 100 | 36% | High (cheap code fix) | Post-process |
| 2. Input truncation / crop | `dev_003`, `dev_042` | 12 / 100 | 24% | High (config/data fix) | Preprocess |
| 3. Label noise / ambiguous GT | `dev_027`, `dev_071` | 8 / 100 | 16% | Unfixable by model | Dataset GT |
| 4. True modeling / reasoning error | `dev_055`, `dev_091` | 12 / 100 | 24% | Medium (harder) | Model / training |

**Decision rule:**
1. Always harvest **high-ceiling, cheap-fix** buckets (bugs, preprocessing, formatting, decoding) before launching expensive retraining.
2. Never chase a bucket whose ceiling is smaller than your run-to-run evaluation variance.
3. Log the error-analysis summary JSON on disk and record it with `melio.py finding add --kind finding --status verified --rung R8-error-repr --evidence logs/error_analysis.json ...`.
