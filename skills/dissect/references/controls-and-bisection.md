# Dissect Reference — Controls & Boundary Bisection

Use this pack during **`dissect` Phases 1–3** to pinpoint the exact first diverging pipeline boundary and isolate bugs with cheap, high-signal controls before retraining.

## 1. Stage-by-Stage Boundary Instrumentation Template

Run a fixed deterministic micro-batch (`1–8` samples, fixed seed) through every boundary and dump a JSON summary (`logs/dissect_boundaries.json`) so you can compare actual vs. expected numbers side by side:

| Stage Boundary | What to Log | Common Failure Signatures |
|---|---|---|
| `0. raw_data` | Sample IDs, raw shape/length, label distribution, file existence | Broken symlinks, corrupt images, empty texts, swapped IDs |
| `1. preprocess` | Value range `[min, max]`, mean, std, dtype, channel/token order | `[0, 255]` vs `[-1, 1]` vs `[0, 1]`; RGB vs BGR; wrong resize interpolation |
| `2. dataloader_collator` | Batch shapes, padding mask ratio, attention mask polarity, label shift | Inverted mask (`0`/`1` swapped), missing `-100` ignore index, off-by-one target shift |
| `3. encoder_tokenizer` | Token/latent shape, OOV/UNK rate, finite check, norm distribution | Missing BOS/EOS, silent truncation, wrong latent scale factor |
| `4. forward_logits` | Activation min/max/std, finite check, logit entropy / variance | Dead ReLU/SiLU, saturated logits, FP16 overflow, accidental `eval()`/`train()` mismatch |
| `5. loss_and_grads` | Per-term loss values, global & per-module grad norm, % zero/non-finite grads | Detached graph (`grad is None`), frozen head/adapter, exploding norm in 1 layer |
| `6. postprocess_decoder` | Decoded value range, clamping rate, token detokenization fidelity | Double-denormalization, clipped dynamic range, broken stop-token stripping |
| `7. metric_input` | Exact pair `(pred, target)` saved to disk, sample alignment hash | Misaligned filenames/order, implicit resize/lowercase inside evaluator |

**Bisection rule:** Find the **earliest** stage where actual diverges from expected. Never patch stage `k+2` when stage `k` is already wrong.

## 2. Core Cheap-First Controls

### Control A: 1-Batch Overfit (`C-1batch-overfit`)
- Freeze augmentation, dropout, weight decay, and stochastic sampling.
- Train on `1–8` fixed samples for `50–200` steps.
- **Pass criterion:** Loss drops monotonically near zero (or exact task floor) and predictions match targets on that batch.
- **If it fails:** Stop all dataset/scaling hypotheses—you have a bug in loss, labels, masks, gradients, optimizer wiring, or model forward pass.

### Control B: Zero / Shuffled Negative Control (`C-neg-control`)
- Destroy the supposed predictive signal: zero out conditioning embeddings/images, shuffle labels across samples, or pass empty retrieved context.
- **Pass criterion:** Performance collapses cleanly to the registered negative-control bound (`[Ceiling]` for `min`-is-better metrics, `[Floor]` for `max`-is-better metrics).
- **If it does NOT collapse:** You have label leakage, a target shortcut, dead conditioning (model ignores input), or a broken metric wrapper.

### Control C: Identity / Round-Trip Control (`C-identity-roundtrip`)
- Pass ground truth through every reversible transform in the pipeline without the learned model: `raw -> preprocess -> encode -> decode -> postprocess -> metric(reconstructed, raw)`.
- **Pass criterion:** Score sits close to the registered positive-control / GT bound (`[Floor]` for `min`-is-better metrics, `[Ceiling]` for `max`-is-better metrics) and visual/text inspection looks faithful.
- **If it degrades:** Your encoder/VAE, tokenizer, crop/resize, or serialization path bounds performance before training even starts.

### Control D: Train / Eval Input Parity (`C-parity`)
- Feed identical raw samples through both the training and inference/eval preprocessing paths with randomness disabled.
- **Pass criterion:** Exact tensor/token, shape, dtype, value-range, and mask-polarity parity (see `references/protocol-and-parity.md` §2).
- **If it fails:** Unify train and eval preprocessing behind one shared transform utility before any further training.

### Control E: Deterministic Replay / Config Diff (`C-replay-diff`)
- Fix random seeds and replay the exact failing slice against the last known-good commit or resolved config.
- Diff both `git diff` and the fully resolved runtime config (including env vars, defaults, and library versions).
- **If behavior diverges under identical inputs:** Bisect the config or commit diff one change at a time until the first diverging change is isolated.

### Control F: Objective / Loss-Share Audit (`C-loss-audit`)
Before blaming or redesigning the model architecture when a target property (style, fidelity, grounding, calibration) is strong inside an encoder/probe yet weak in the actual model output, inspect training logs (`log.csv`, TensorBoard/W&B scalars) and fill this table:

| Loss Term | Tensor / Module Acted On (Input/Encoder vs. Output) | Raw Value (Early -> Late) | Weight | Weighted Share of Total Loss (%) | Output Grad Verified? |
|---|---|---|---|---|---|
| `<loss_main>` | Output / generator / decoder | | | | |
| `<loss_aux>` | Encoder / discriminator / critic | | | | |

- **Pass criterion:** The loss terms responsible for the target capability act directly on the **output** (not only on an upstream encoder) and carry a meaningful weighted share of the total gradient throughout training.
- **Classic failure signature:** Auxiliary or encoder-side losses drop near zero early (solved locally) while the output-side loss receives ~1% of the weighted signal?producing high encoder probe accuracy alongside weak generated outputs.
- **Cost:** Minutes (read existing logs + one backward grad-norm check). Always run before any architectural change.

### Rung 7: Oracle Ground-Truth Substitution (`R7-oracle-sub`)
In multi-stage pipelines (retriever + reader, planner + executor, style encoder + generator, detector + tracker):
- Swap **ground truth** into one upstream module at a time while keeping downstream modules fixed.
- Record the score jump $\Delta_i = \text{score}(\text{oracle}_i) - \text{score}(\text{full})$.
- **Interpretation:** A large $\Delta_i$ proves module $i$ is a true bottleneck; $\Delta_i \approx 0$ proves upstream module $i$ is *not* the limiting factor—look downstream instead.

## 3. Intermediate Confound Diff Checklist

After any candidate fix or intervention, log **both** the target metric delta and at least 3 intermediate statistics against the baseline on the exact same `dev` slice:
- **Training/Optimization:** per-component loss ratio, grad norm p50/p99, update-to-weight ratio.
- **Output Distribution:** mean/std of output length, class/token entropy, refusal/empty rate, pixel mean/contrast/stroke density.
- **System / Alignment:** number of evaluated samples (`N`), truncation rate, timeout/fallback rate.

If the target metric improved while an unintended intermediate stat shifted sharply (e.g., shorter responses gaming a length-biased judge, darker strokes gaming an edge metric), log the finding as `--status confounded` via:
```bash
python scripts/melio.py finding add \
  --kind finding \
  --status confounded \
  --rung "P3-confound-diff" \
  --claim "Metric improved by +X, but intermediate stat Y shifted by Z (confound)." \
  --evidence logs/confound_diff.json
```
