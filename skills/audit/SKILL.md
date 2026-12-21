---
name: audit
description: End 1 — 6-point evidence-before-claims gate, backward ablation / earned-complexity check, dev-only selection enforcement, locked test evaluation, and programmatic artifact verification before presenting results.
---

# Audit — Falsification, Earned Complexity & Evidence Gate

`audit` is the final quality barrier before declaring an experiment complete, picking a winning checkpoint/variant, running a locked `test` evaluation, or presenting any chart, image grid, or CSV to the human. Its job is adversarial verification: try to **disprove** your own win before claiming it.

## Iron Law

**NO COMPLETION CLAIMS, CHECKPOINT PICKS, OR SENT ARTIFACTS WITHOUT FRESH VERIFICATION EVIDENCE.**

<HARD-GATE>
Do NOT claim success, recommend a winning run, or present plots/grids/tables to the human until ALL SIX audit checks pass with fresh output in the **current turn**:
1. **Fresh execution stdout** in the current turn (never cite recalled scores, earlier turns, or "should pass").
2. **Eval-hash parity** confirmed via `melio.py results render` (zero mixed `eval_hash`es, zero `[STALE]` picks).
3. **`dev`-only selection** verified (`--pick` never called on `test`; `test` evaluated at most once only after freezing all choices).
4. **Intermediate confound diff** checked for every claimed gain (proving the win is not a shortcut, leakage, or unintended distribution shift).
5. **Backward ablation / earned complexity** checked for multi-component campaigns (every added component must prove net positive value on `dev`, or be removed).
6. **Programmatic artifact verification** (`melio.py verify-artifact`) + direct visual/content inspection passed for every PNG, CSV/TSV, or JSON/JSONL artifact before presenting it.
</HARD-GATE>

## Step-by-Step Protocol

### 1. Enter `audit` & Freeze Decisions
```bash
python scripts/melio.py state set \
  --stage audit \
  --next "Run 6-point evidence gate before making completion claims or test eval."
```
Freeze all modeling, prompting, checkpoint, and decoding decisions based **strictly on `dev`**. Do not make "one last tweak" after looking at `test`.

### 2. Verify Eval-Hash Parity & Leaderboard Integrity
Re-render `.melio/RESULTS.md` and inspect the fresh output in the current turn:
```bash
python scripts/melio.py results render
```
Check every row you plan to cite:
- All compared runs share the **exact same `eval_hash`**.
- No cited pick carries a `[STALE]` badge.
- Any `[CONTAMINATED: N overlaps]` badge is explicitly disclosed (never hidden).
- Reference rows (`[Floor]`, `[Ceiling]`, `[Reference]`) frame the claimed delta honestly.

If marking the frozen `dev` winner:
```bash
python scripts/melio.py run score \
  --run "<winning_run_name>" \
  --metric <metric_id> \
  --dataset <dev_name> \
  --score <val> \
  --evidence <path/to/dev_eval.json> \
  --pick
```
(MeLio hard-blocks `--pick` on any `test`-role dataset.)

### 3. Adversarial Confound & Backward Ablation Audit
Before declaring victory, actively try to falsify the gain:
1. **Intermediate confound check:** Confirm the baseline-vs-winner intermediate statistics diff (output length, contrast/stroke width, class prior, refusal rate, retrieval volume, latency) is logged in `FINDINGS.md` and does not explain away the score delta.
2. **Earned complexity (backward ablation):** For any **Campaign** that added multiple components (`A + B + C`), verify that removing each component individually degrades `dev` performance (or document the explicit ablation exception approved by the human). Delete dead complexity that adds zero verified gain.
3. **Negative / regression check:** Confirm the project's regression tests and cheap sanity controls still pass on the winning code/checkpoint (fresh stdout in current turn).

### 4. Locked Holdout (`test`) Evaluation (If Applicable)
Only **after** Steps 1–3 pass and the winning configuration is frozen on `dev`:
1. Run the locked `eval_hash` evaluation on the `test`-role dataset **once**.
2. Log the result **without `--pick`**:
   ```bash
   python scripts/melio.py run score \
     --run "<winning_run_name>" \
     --metric <metric_id> \
     --dataset <test_name> \
     --score <val> \
     --evidence <path/to/test_eval.json>
   ```
3. Never iterate on `test`. If `test` diverges sharply from `dev`, report the exact gap honestly, log a `finding`, and decide with the human whether to open a new `dissect` investigation on split shift.

### 5. Verify Every Outgoing Artifact Before Presenting
Run `melio.py verify-artifact` on **every** figure, comparison grid, CSV/TSV table, or JSON/JSONL summary before showing or sending it:
```bash
# For a comparison image grid (e.g., 4 rows x 3 cols):
python scripts/melio.py verify-artifact outputs/comparison_grid.png --grid-rows 4 --grid-cols 3

# For a CSV/TSV results table:
python scripts/melio.py verify-artifact outputs/summary.csv --min-rows 5

# For a JSON/JSONL metrics dump:
python scripts/melio.py verify-artifact outputs/dev_eval.json
```
After programmatic checks exit `0`, inspect rendered plots/images directly (check labels, axes, crops, blank panels, legibility). Never send an unverified artifact.

### 6. Log Verified Audit Verdict
```bash
python scripts/melio.py finding add \
  --kind finding \
  --status verified \
  --claim "Audit passed for <winning_run_name>: dev=<val>, test=<val>, eval_hash=<hash>, artifacts verified." \
  --evidence <path/to/eval_output.json> \
  --cmd "python scripts/melio.py results render"
```

## Rationalization Table

| Excuse | Reality |
|---|---|
| "The evaluation already passed two turns ago, I don't need to re-run or re-render." | Code edits, config changes, or compaction happen silently. Only fresh command output from the current turn counts as evidence. |
| "The old baseline had a slightly different `eval_hash`, but the difference shouldn't matter." | Mixing `eval_hash`es produces invalid deltas. Re-evaluate the baseline under the locked hash or state explicitly that scores are incomparable. |
| "We combined 3 tricks and `dev` went up, so all 3 tricks must be helping." | Frequently 1 trick carries +2.0 while another hurts -0.5 or adds pure maintenance cost. Backward-ablate so every component earns its keep. |
| "The PNG image grid saved with exit code 0, so it's ready to send to the user." | Exit code 0 regularly produces blank strips, empty tiles, clipped panels, or swapped labels. Always run `melio.py verify-artifact` and inspect visually. |
| "`test` was slightly lower on checkpoint A, let me check checkpoint B on `test` too." | Selecting on `test` contaminates the holdout and invalidates the benchmark. All selection happens on `dev`. |

## State Transition

- Enter `audit`:
  ```bash
  python scripts/melio.py state set --stage audit --next "Run 6-point evidence gate and verify artifacts."
  ```
- If any audit check fails -> return to **`dissect`** (for unexplained failure/confound) or **`iterate`** (for missing ablation/re-eval):
  ```bash
  python scripts/melio.py state set --stage dissect --clear-rungs --next "Investigate audit failure: <exact discrepancy>."
  ```
- Once all 6 checks pass -> advance to **`distill`**:
  ```bash
  python scripts/melio.py state set --stage distill --next "Synthesize findings, run retro metrics, and promote durable lessons."
  ```
