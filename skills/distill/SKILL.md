---
name: distill
description: End 2 — Periodic synthesis of continuous FINDINGS.md and RESULTS.md, honest separation of verified vs. retracted claims, empirical retro (time-to-root-cause, wasted compute, broken artifacts, ETA accuracy), and promotion of durable lessons into LESSONS.md.
---

# Distill — Synthesis, Retrospective & Compounding Memory

`distill` turns raw daily experiment logs into compounding institutional knowledge. At the end of a milestone, campaign, or research day, it synthesizes `.melio/FINDINGS.md` and `.melio/RESULTS.md`, audits process friction honestly (including retracted claims and wasted compute), and promotes recurring, actionable rules into `.melio/LESSONS.md` so future sessions never repeat the same mistakes.

## Iron Law

**NO MILESTONE CLOSES WITHOUT SEPARATING VERIFIED CLAIMS FROM RETRACTIONS AND PROMOTING RECURRING FAILURE PATTERNS INTO `.melio/LESSONS.md`.**

<HARD-GATE>
Before closing a milestone or marking the workspace `idle`:
1. Inspect the full relevant slice of `.melio/FINDINGS.md` (via `melio.py finding list`) and `.melio/RESULTS.md` (via `melio.py results render`)—never summarize from chat memory.
2. Explicitly separate **verified/supported** findings from **rejected/confounded/retracted** claims (with retraction IDs and root causes).
3. Compute and report the 5-metric process retrospective (time-to-root-cause, wasted compute, retracted claims, broken artifacts caught, ETA accuracy).
4. Promote only concise, reusable, evidence-backed rules into `.melio/LESSONS.md` via `melio.py lesson add --text ... --source <ID>` and update `.melio/STATE.md`.
</HARD-GATE>

## Step-by-Step Protocol

### 1. Gather Disk Truth Over the Period
Inspect all recorded findings, retractions, results, and existing lessons:
```bash
python scripts/melio.py finding list --since YYYY-MM-DD
python scripts/melio.py finding list --status retracted
python scripts/melio.py results render
python scripts/melio.py lesson list
```
(Omit `--since` when synthesizing an entire campaign from start to finish.)

### 2. Synthesize Verified Knowledge vs. Dead Ends
Produce a crisp, scannable milestone synthesis (presented to the user and logged as a `decision` or `finding` in `FINDINGS.md` if saving a report file):
1. **Verified / Supported Claims:** Bullet each confirmed finding with its `F-NNN` ID, `eval_hash`, `dev` (and locked `test`, if audited) score delta, and evidence path.
2. **Rejected, Confounded & Retracted Claims:** Explicitly list every dead end (`rejected`, `confounded`) and every retraction (`R-NNN` -> original `F-NNN`) with the **exact reason** it failed so future sessions do not resurrect it.
3. **Unresolved Hypotheses & Next Frontier:** List any `open` hypotheses or high-ceiling error buckets from error analysis that merit the next `frame` cycle.

### 3. Run the 5-Metric Empirical Retrospective
Measure process quality honestly rather than only celebrating wins:
- **Time-to-root-cause:** How long (wall-clock / number of probes) did it take to isolate each failure in `dissect`? Did cheap controls run before retraining?
- **Wasted compute:** How many GPU-hours / API runs were burned on ungrounded configs, stale `eval_hash`es, or unisolated bugs?
- **Retracted claims:** Count of `R-NNN` retractions and what caused each premature claim.
- **Broken artifacts caught:** How many blank grids, malformed CSVs, or mislabeled plots were caught by `verify-artifact` (or slipped past)?
- **ETA accuracy:** Compare `melio.py eta` projections against actual completion times and note any throughput drift causes.

### 4. Promote Durable Lessons (Capped at 30 Active Rules)
Promote a lesson **only** if it is:
- **Actionable and specific** (tells a future session exactly what to check, avoid, or assert),
- **Reusable across future tasks** (not a one-off typo),
- **Backed by a real finding/retraction ID** (`--source F-NNN` or `R-NNN`).

```bash
python scripts/melio.py lesson add \
  --text "<One concise, imperative rule backed by observed evidence>" \
  --source <F-NNN|R-NNN>
```
MeLio automatically deduplicates entries and caps `.melio/LESSONS.md` at 30 active bullets (archiving older rules cleanly) so `SessionStart` context stays sharp.

### 5. Close Out Workspace State Cleanly
Clear completed hypotheses/rungs if the campaign is complete, or set the exact next step for the follow-up cycle:
```bash
python scripts/melio.py state set \
  --stage idle \
  --scope none \
  --clear-hypotheses \
  --clear-rungs \
  --clear-decisions \
  --next "Milestone distilled. Run `frame` to scope the next investigation."
```
(If continuing into another round of the same campaign, keep `active_spec` and set `--stage frame` or `--stage iterate` with the exact next step instead.)

## Rationalization Table

| Excuse | Reality |
|---|---|
| "We got the final score and shipped—we don't need a retrospective." | Without `distill`, the next session forgets why dead ends failed and repeats the exact same wasted compute and eval bugs. |
| "Let's leave out the retracted claims so the summary looks cleaner." | Hiding retractions guarantees future sessions will retry disproven ideas. Retractions are high-value negative knowledge. |
| "I'll dump every single finding from today into `LESSONS.md`." | Bloated lessons dilute startup attention and trigger premature archival. Promote only concise, reusable, high-leverage rules. |
| "I can summarize today's experiments from memory without running `finding list`." | Chat memory drops exact IDs, `eval_hash`es, and earlier retractions. Always read `.melio/FINDINGS.md` and `.melio/RESULTS.md` from disk. |
| "No need to update `STATE.md`—we're done for today." | A stale `STATE.md` misroutes the next session on `SessionStart` and triggers the `Stop` staleness nudge. Always close state cleanly. |

## State Transition

- Enter `distill`:
  ```bash
  python scripts/melio.py state set --stage distill --next "Synthesize FINDINGS.md/RESULTS.md and promote durable lessons."
  ```
- Close milestone (`idle`):
  ```bash
  python scripts/melio.py state set --stage idle --scope none --clear-hypotheses --clear-rungs --next "Ready for next `frame` cycle."
  ```
- Or start the next cycle directly (`frame`):
  ```bash
  python scripts/melio.py state set --stage frame --clear-rungs --next "Frame next investigation using distilled lessons."
  ```
