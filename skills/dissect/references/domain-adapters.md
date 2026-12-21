# Dissect Reference — Domain Diagnostic Adapters

Use this pack alongside **`dissect` Phases 1–2** to select domain-specific probes instead of generic trial-and-error.

## 1. Vision & Generative Models (Diffusion, Flow Matching, GANs, Vision Encoders)

**High-frequency failure modes:**
- **Range / color / resize skew:** `[0, 255]` vs `[0, 1]` vs `[-1, 1]`; RGB vs BGR; aspect-ratio squashing; VAE scaling factor mismatch (`0.18215` vs model-specific scale/shift).
- **Conditioning collapse or bleed:** Unconditional drop rate misconfigured, CFG scale mismatch between train/eval, reference crop alignment off, cross-attention mask inverted.
- **Sampler & schedule mismatch:** Prediction type mismatch (`epsilon` vs `v_prediction` vs `x0`/velocity), timestep indexing off-by-one, EMA weights forgotten at eval time.
- **Metric artifacts:** FID/HWD/CLIP sensitive to contrast, stroke thickness, background padding color, or implicit image resizing inside the evaluator.

**Fastest discriminating probes:**
1. **VAE / encoder round-trip (`C-identity-roundtrip`):** Encode and decode ground truth directly—verify latent mean/std and reconstruction fidelity.
2. **CFG / step sweep on `dev` (`R6-inference-sweep`):** Sweep guidance scale (`1.0, 1.5, 2.0, ...`) and step count before touching training.
3. **Zero-conditioning control (`C-neg-control`):** Zero out style/text/image conditioning and confirm outputs actually change.
4. **Visual grid + programmatic check:** Save a labeled comparison grid (`GT | Baseline | Candidate`) and verify via `melio.py verify-artifact grid.png --grid-rows R --grid-cols C` before inspecting.

## 2. LLMs, NLP, RAG & Agentic Workflows

**High-frequency failure modes:**
- **Template & tokenization skew:** Missing BOS/EOS, double BOS, wrong chat template markers, trailing whitespace/newline differences, silent right-truncation cutting off instructions or context.
- **Masking & loss bugs:** Loss computed on prompt tokens instead of assistant response only, padding tokens not masked to `-100`, left- vs right-padding mismatch in batched generation.
- **Retrieval & tool bottlenecks (RAG / Agents):** Poor chunk boundaries, embedding model mismatch between index and query, brittle regex/JSON parser discarding valid answers, context overflow.
- **Judge & benchmark confounds:** LLM-as-judge verbosity bias, position bias (A vs B ordering), prompt leakage, stochastic decoding variance (`temperature > 0`) masking real deltas.

**Fastest discriminating probes:**
1. **Raw token inspection (`P1-boundary-bisect`):** Decode exact input IDs and label-masked IDs (`label != -100`) for 2 samples to confirm special tokens and loss mask.
2. **Oracle retrieval / oracle tool substitution (`R7-oracle-sub`):** Feed ground-truth documents or tool outputs directly to the LLM to split retriever errors from generator errors.
3. **Greedy deterministic decoding (`R6-inference-sweep`):** Compare `temperature=0` first; if using LLM-as-judge, swap A/B order to check position bias.
4. **Empty-context negative control (`C-neg-control`):** Remove retrieved context to verify the model is grounded in context rather than parametric memorization.

## 3. Tabular, Time-Series & Reinforcement Learning (RL)

**High-frequency failure modes:**
- **Temporal & target leakage (Tabular / Time-Series):** Scalers/imputers fit on train+dev, random split instead of time/entity split, future covariates leaking into lag features, rolling windows crossing entity boundaries.
- **Trivial baseline illusion:** A persistence forecast (`y_hat[t] = y[t-1]`) or majority-class predictor beats a complex deep model when metrics aren't calibrated.
- **Reward & environment bugs (RL):** Reward scale/clipping mismatch, wrong episode termination vs truncation bootstrapping (`terminated` vs `truncated`), observation normalization stats frozen or drifting at eval, advantage normalization NaN on zero-std batch.
- **Seed variance masking signal (RL):** Single-seed comparisons mistaking noise for improvement.

**Fastest discriminating probes:**
1. **Persistence / shuffled-feature control (`C-neg-control`):** Compare against simple lag/majority baseline and shuffled features; inspect feature importance for suspiciously perfect predictors (leakage).
2. **Entity & timestamp overlap check (`melio.py dataset overlap`):** Verify zero entity/time-window leakage across splits.
3. **RL toy-env & return decomposition (`C-1batch-overfit` + `P1-boundary-bisect`):** Verify policy solves a tiny sanity environment, log value-function explained variance, KL divergence, entropy, and reward component breakdown per step.
4. **Multi-seed check on `dev`:** Report mean and spread across fixed seeds before declaring any RL gain.
