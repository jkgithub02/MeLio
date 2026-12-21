# MeLio

**MeLio** is a standalone, cross-platform AI/ML research and engineering workflow plugin for **Antigravity** and **Claude Code**. It combines empirical research methodology (Strong Inference, data/evaluator grounding, boundary-bisection debugging, error-analysis ceilings, and adversarial auditing) with disk-first anti-amnesia memory (`.melio/`), lifecycle safety hooks, and a zero-dependency Python 3.10+ CLI.

- **Zero external dependencies:** Pure Python 3.10+ standard library.
- **Cross-platform:** Identical behavior on Windows (PowerShell / `cmd`) and Linux/macOS (`bash` / `sh`) via `hooks/run-melio.cmd`.
- **Dual-platform native integration:** Antigravity (`plugin.json` + root `hooks.json`) and Claude Code (`.claude-plugin/plugin.json` + `hooks/hooks.json`).
- **Safe coexistence:** Zero dependency on other plugins; unflagged commands and repositories without `.melio/` never auto-approve (Claude Code returns `{}` to defer to its own permission rules; Antigravity returns `{"decision": "ask"}` to respect its Always-Allow cache).

---

## Workflow Lifecycle & The 8 Skills

Every AI/ML task enters through **`compass`**, re-hydrates ground truth from `.melio/` on disk, and follows either the **Beginning -> Middle -> End** research arc or **`dissect`** whenever something breaks or underperforms:

```text
[User Request] ──► compass (loads .melio/STATE.md + LESSONS.md; never guesses)
                     │
       ┌─────────────┴──────────────────────┐
       ▼                                    ▼
  [BEGINNING]                          [TROUBLE / GAP]
  1. frame     (Probe/Study/Campaign,       │
                >=2 hypotheses,             ▼
                variable roles,          dissect
                human approval)         (1. boundary stats
       │                                 2. cheap controls R0-R8
  2. ground    (data/overlap audit,      3. single-var falsification
                metric calibration,      4. source fix + 3-strikes)
                eval_hash + spec)           │
       │                                    │
  3. blueprint (placeholder-free plan,      │
                controls, stop rules)       │
       │                                    │
       ▼                                    │
   [MIDDLE]                                 │
  4. iterate   (single-var execution, ◄─────┘
                subagent isolation,
                error-analysis ceiling,
                continuous FINDINGS.md)
       │
       ▼
    [END]
  5. audit     (6-point evidence gate,
                backward ablation,
                dev-only pick,
                verify-artifact)
       │
  6. distill   (verified vs. retracted,
                compute/ETA retro,
                LESSONS.md promotion)
```

| Skill | Phase | Core Enforcement |
|---|---|---|
| [`compass`](skills/compass/SKILL.md) | Router | Reads `.melio/` disk state before acting; defers pure non-ML SWE repos cleanly. |
| [`frame`](skills/frame/SKILL.md) | Beginning 1 | One-way scope ratchet (`Probe`/`Study`/`Campaign`), >=2 competing hypotheses, variable classification, human approval gate. |
| [`ground`](skills/ground/SKILL.md) | Beginning 2 | Dataset roles + overlap audit, metric floor/ceiling/reference/sensitivity, protocol diff, locked `eval_hash`, working baseline + negative controls, spec contract. |
| [`blueprint`](skills/blueprint/SKILL.md) | Beginning 3 | Translates approved spec into a placeholder-free execution plan with exact commands, budgets, and stop rules. |
| [`iterate`](skills/iterate/SKILL.md) | Middle 1 | One scientific variable at a time, subagent log isolation, intermediate confound diffs, Andrew Ng error-analysis ceiling, immediate disk logging. |
| [`dissect`](skills/dissect/SKILL.md) | Middle 2 | 4-phase root-cause isolation (boundary bisection, cheap controls & Rungs 0–8, single-var falsification, minimal fix + 3-strikes stop) with 4 modular reference packs. |
| [`audit`](skills/audit/SKILL.md) | End 1 | 6-point evidence gate: fresh stdout, `eval_hash` parity, `dev`-only selection, confound diff, backward ablation, programmatic artifact verification. |
| [`distill`](skills/distill/SKILL.md) | End 2 | Synthesizes continuous `FINDINGS.md` + `RESULTS.md`, audits retractions/wasted compute/ETA error, and promotes durable rules into `.melio/LESSONS.md` (capped at 30). |

---

## Installation

### Prerequisites
- Python **3.10+** available on `PATH` as `python`, `python3`, or Windows `py -3`.

### Antigravity
MeLio ships with native Antigravity manifests at the repository root (`plugin.json`, `hooks.json`, `rules/AGENTS.md`, `skills/`).

1. Clone or copy this repository into your Antigravity plugins directory (or add the path to your Antigravity plugin configuration):
   ```bash
   git clone <repo-url> ~/.gemini/config/plugins/melio
   ```
2. Restart or reload your Antigravity session. On `SessionStart`, Antigravity automatically loads `compass` and injects `.melio/STATE.md` + `.melio/LESSONS.md` when working inside a MeLio-initialized workspace.
3. Active hooks in Antigravity (`hooks.json`):
   - `SessionStart` — anti-amnesia state & lessons injection
   - `PreToolUse` (`run_command`) — `.melio/policy.json` safety & protocol guardrails
   - `Stop` — one-shot staleness nudge if `.melio/STATE.md` lags behind new findings

### Claude Code
MeLio ships with Claude Code plugin manifests at `.claude-plugin/plugin.json` and `hooks/hooks.json`.

1. Load directly for a session:
   ```bash
   claude --plugin-dir /path/to/melio
   ```
   Or install it into your local Claude Code plugins directory / marketplace configuration pointing to this repository.
2. Active hooks in Claude Code (`hooks/hooks.json`):
   - `SessionStart` (`startup|clear|compact`) — anti-amnesia state & lessons injection
   - `PreCompact` — writes `.melio/.compact_snapshot.json` before context compaction
   - `PreToolUse` (`Bash`) — `.melio/policy.json` safety & protocol guardrails

---

## Disk-First Workspace Memory (`.melio/`)

Initialize any AI/ML project workspace once:
```bash
python scripts/melio.py init --name "my-ml-project"
```
This creates:
- `.melio/STATE.md` (+ `state.json`) — compact current state strictly bounded to <=80 lines.
- `.melio/FINDINGS.md` (+ `findings.jsonl`) — single continuous chronologically dated lab logbook (`## YYYY-MM-DD`) where retractions strike through the original entry and append an `R-NNN` record under today's date.
- `.melio/RESULTS.md` (+ `registry.json`) — hash-isolated score tables (never mixes distinct `eval_hash`es), `[Floor]`/`[Ceiling]`/`[Reference]` rows, `[STALE]` pick invalidation, `[CONTAMINATED]` badges, and hard blocks on `--pick` for `test`-role datasets.
- `.melio/LESSONS.md` (+ `lessons.json`) — deduplicated, curated rules capped at 30 active bullets.
- `.melio/policy.json` — configurable Hybrid safety rules (`rm_protected`, `non_pid_kill`, `disallowed_gpu`, `test_set_access`, `train_without_spec`).
- `.melio/specs/` & `.melio/plans/` — approved grounding specs and execution blueprints.

---

## CLI Quick Reference (`scripts/melio.py`)

Pass `--root <project_dir>` before the subcommand if invoking from outside the project root.

```bash
# Workspace & State
python scripts/melio.py init --name "<project>" [--force]
python scripts/melio.py state show
python scripts/melio.py state set --stage <idle|frame|ground|blueprint|iterate|dissect|audit|distill> \
  [--scope <none|probe|study|campaign>] [--spec <path>] [--plan <path>] [--eval-hash <hash>] \
  [--next "<text>"] [--add-hypothesis <H-NNN>] [--clear-hypotheses] \
  [--add-rung <tag>] [--clear-rungs] [--add-decision "<text>"] [--clear-decisions]
python scripts/melio.py state job-add --id <id> --pid <pid> [--gpus <ids>] --cmd "<cmd>" [--eta "<eta>"]
python scripts/melio.py state job-done --id <id>

# Continuous Dated Findings & Retractions
python scripts/melio.py finding add --kind <hypothesis|finding|decision> \
  --status <open|hypothesis|verified|supported|rejected|confounded|retracted> \
  --claim "<claim>" [--evidence <path>] [--cmd "<cmd>"] [--hypothesis <H-NNN>] [--rung <tag>] [--eval-hash <hash>]
python scripts/melio.py finding retract <ID> --reason "<why>" [--evidence <path>]
python scripts/melio.py finding list [--status <status>] [--since YYYY-MM-DD]

# Datasets, Metrics, Eval Hash & Results
python scripts/melio.py dataset register <name> --role <train|dev|test> --path <path>
python scripts/melio.py dataset overlap <train_name> <eval_name> [--key-file-a <p>] [--key-file-b <p>]
python scripts/melio.py metric register <id> --impl <path> --direction <min|max> \
  [--floor <f>] [--ceiling <f>] [--ref-name <name> --ref-expected <f> --ref-reproduced <f>] [--sensitivity-notes "<notes>"]
python scripts/melio.py eval-hash compute --metric <id> --config <json_or_file> [--lock]
python scripts/melio.py run name --baseline <json_or_file> --run <json_or_file> [--prefix <name>]
python scripts/melio.py run score --run <name> --metric <id> --dataset <ds> --score <float> \
  --evidence <path> [--eval-hash <hash>] [--pick] [--baseline <name>] [--config-diff "<diff>"]
python scripts/melio.py results render [--metric <id>] [--eval-hash <hash>]

# Verification, Ops & Compounding Lessons
python scripts/melio.py verify-artifact <path> [--min-rows N] [--grid-rows R --grid-cols C]
python scripts/melio.py eta <log_file> --done-regex "<regex>" --total <N> [--window <M>]
python scripts/melio.py storage-map <path> [<path> ...]
python scripts/melio.py lesson add --text "<rule>" [--source <ID>]
python scripts/melio.py lesson list
```

---

## Verification & Tests

Run the full zero-dependency unit and integration test suite:
```bash
python -m unittest discover -s tests -v
```
