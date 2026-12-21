# Dissect Reference — Protocol Diff, Train/Eval Parity & Data Lineage

Use this pack during **`ground`** and **`dissect` Rungs `R0`, `R1`, `R5`** whenever scores fail to reproduce a baseline or diverge unexpectedly between training and evaluation.

## 1. Baseline-Protocol Diff Matrix (`R0-baseline-repro` & `R1-protocol-diff`)

Before attributing a metric gap to model quality, reproduce the reference baseline on your exact evaluator (`R0`) and fill out every row of this diff matrix (`R1`):

| Protocol Axis | Reference / Paper / Prior Run | Current Run | Match? | Risk if Different |
|---|---|---|---|---|
| **Dataset split & filtering** | Exact split file, sample count `N`, dropped/corrupt items | | | Different difficulty mix invalidates delta |
| **Input resolution / context window** | Image `H x W`, aspect ratio/padding, max tokens, truncation side | | | Silent crop/truncation destroys signal |
| **Preprocessing & normalization** | Mean/std, color space, resize filter (bilinear/bicubic/lanczos), Unicode/whitespace norm | | | Distribution shift at step 0 |
| **Tokenization / prompt template** | Tokenizer revision, chat template, BOS/EOS, system prompt, few-shot order | | | Massive swing in LLM/VLM accuracy |
| **Conditioning / reference inputs** | Reference crop count, style/context budget, mask dilation | | | Under- or over-conditioned generation |
| **Sampler / decoding settings** | Solver, step count, CFG/guidance scale, temperature, top-p, beam width, stop strings | | | Often larger effect than retraining |
| **Post-processing** | Output resize/crop, binarization/threshold, regex parser, answer extraction | | | Format bugs look like reasoning failures |
| **Metric code & version** | Exact package version, backbone checkpoint (e.g., Inception/HWD/CLIP/judge model), aggregation (micro vs. macro) | | | Scores from different evaluators are incomparable |
| **Seeds & hardware precision** | Seed set, FP32 vs BF16 vs FP16, deterministic flags | | | Variance or precision overflow |

Record any discovered protocol gap in `FINDINGS.md` (`--rung R1-protocol-diff`) and update the canonical eval config + lock a fresh `eval_hash` if the evaluator itself must change:
```bash
python scripts/melio.py eval-hash compute --metric <metric_id> --config <eval_config.json> --lock
```

## 2. Train / Eval Input Parity Test (`R5-train-eval-parity`)

Silent train/eval skew is one of the highest-frequency root causes in empirical ML. Run a deterministic 5-sample parity script that feeds the **exact same raw items** through both the training input builder and the inference/eval input builder, and asserts equivalence on:
1. **Exact tensor / token equality** (or documented tolerance `< 1e-6` for deterministic transforms; zero random augmentation during parity check).
2. **Shape, dtype, channel layout, and value range** (`min`, `max`, `mean`, `std`).
3. **Mask polarity and padding side** (left-pad vs right-pad in batched generation; boolean `True=keep` vs `True=mask`).
4. **Model mode and wrappers** (`model.eval()`, EMA weights loaded vs raw weights, LoRA merged vs unmerged, KV-cache parity vs uncached forward).

Log the parity result on disk (`logs/parity_check.json`) and record it with `--rung R5-train-eval-parity`. If any assertion fails, fix the shared transform utility so train and eval call one source of truth—never maintain two separate copies of preprocessing code.

## 3. Data-Lineage & Contamination Overlap Audit

Whenever `dev` or `test` scores look suspiciously high, or when splitting datasets by sample rather than by **entity** (writer, user, document, patient, video, repository, prompt template):
1. Verify physical storage paths and symlinks first:
   ```bash
   python scripts/melio.py storage-map <train_path> <dev_path> <test_path>
   ```
2. Run deterministic overlap auditing:
   ```bash
   python scripts/melio.py dataset overlap <train_name> <dev_name>
   python scripts/melio.py dataset overlap <train_name> <test_name>
   ```
   When entity IDs live in separate manifest files (e.g., writer IDs, doc hashes, prompt stems), pass explicit key lists:
   ```bash
   python scripts/melio.py dataset overlap <train_name> <dev_name> \
     --key-file-a manifests/train_entities.txt \
     --key-file-b manifests/dev_entities.txt
   ```
3. Check for **near-duplicates** beyond exact ID overlap (e.g., cropped/re-encoded images, paraphrased prompts, overlapping time windows in time-series) whenever exact overlap is 0 yet generalization still feels suspicious.
