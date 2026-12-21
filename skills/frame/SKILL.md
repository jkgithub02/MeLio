---
name: frame
description: Beginning 1 — Problem framing, ceremony scaling (Probe/Study/Campaign), Platt's Strong Inference competing hypotheses, and variable classification. Use before starting any new AI/ML investigation, experiment, model/prompt change, or data intervention.
---

# Frame — Problem Framing & Strong Inference

`frame` prevents wasted runs by locking down **what question is being asked**, **which competing hypotheses could explain or solve it** (Platt's *Strong Inference*), **which variables are scientific vs. nuisance vs. fixed** (*Deep Learning Tuning Playbook*), and **how much ceremony the task warrants**—before a single line of code or compute is spent.

## Iron Law

**NO CODE EDITS, DATA MUTATIONS, OR EXPERIMENT LAUNCHES UNTIL SCOPE, COMPETING HYPOTHESES, AND VARIABLE ROLES ARE EXPLICITLY APPROVED BY THE HUMAN.**

<HARD-GATE>
Do NOT write code, edit configs, or launch training/evaluation runs during `frame`.
You MUST:
1. Check `.melio/FINDINGS.md` for past retractions and rejected directions so dead ends are not resurrected.
2. Classify the task as **Probe**, **Study**, or **Campaign** (one-way ratchet: scope may escalate mid-task, never downgrade).
3. For **Study** and **Campaign**, write at least **2 competing hypotheses** and classify variables into **scientific**, **nuisance**, and **fixed**.
4. Log approved hypotheses via `melio.py finding add --kind hypothesis --status open ...` and wait for explicit human approval before proceeding.
</HARD-GATE>

## Step-by-Step Protocol

### 1. Inspect Context & Prior History
Before asking questions or proposing approaches, inspect the repository and prior lab records:
```bash
python scripts/melio.py state show
python scripts/melio.py finding list
python scripts/melio.py finding list --status retracted
python scripts/melio.py lesson list
```
Summarize any relevant prior findings, retractions, or active `eval_hash` so the user sees you did not forget history.

### 2. Classify Ceremony Scope (One-Way Ratchet)
Announce the proposed scope explicitly and get human agreement:

| Scope | When to Use | Required Contract | Next Skill |
|---|---|---|---|
| **Probe** | Bounded diagnostic or feasibility check (minutes; single question, no lasting pipeline change). | 2–3 sentence question + exact probe command + stop rule + human nod. | Execute probe in **`iterate`** (or **`dissect`** if diagnosing a failure) and log to `FINDINGS.md`. |
| **Study** | Focused single-variable intervention, ablation, prompt/retriever tweak, or data fix on an **already grounded** pipeline and locked `eval_hash`. | Short in-chat contract: competing hypotheses, variable roles, locked `eval_hash`, success/stop rule + human approval. | **`iterate`** (or **`ground`** first if eval/data is not yet locked). |
| **Campaign** | New project, new dataset/metric, architecture/algorithm shift, or multi-run investigation. | Full written spec in **`ground`** -> approved worklist in **`blueprint`** -> **`iterate`** -> **`audit`** -> **`distill`**. | **`ground`** |

**One-way ratchet:** If a **Probe** reveals a data/metric flaw or hidden complexity, upgrade to **Study** or **Campaign** immediately. Never downgrade a **Campaign** to a **Probe** to skip grounding.

### 3. Formulate Competing Hypotheses (Strong Inference)
For **Study** and **Campaign** (and optional for **Probe**):
- Propose **>= 2 mutually distinguishable competing hypotheses** (`H1`, `H2`, ...), never a single pet theory.
- For each hypothesis, state:
  1. **Mechanism:** What concrete causal mechanism produces the effect?
  2. **Discriminating prediction:** What observable result would **support** this hypothesis and **falsify** its rivals?
  3. **Cheapest decisive test:** What smallest check distinguishes them before expensive compute?

### 4. Classify Every Variable
Explicitly separate all knobs before proposing an approach:
- **Scientific variables (varied intentionally, one at a time):** The exact hypothesis-bearing factor(s) being tested (e.g., loss weighting, chunking strategy, conditioning signal, reward shaping).
- **Nuisance variables (re-tuned fairly when coupled, or swept only on `dev`):** Knobs that must be adapted so a comparison isn't artificially crippled (e.g., learning rate for a new optimizer, temperature/decoding params, batch-size LR scaling).
- **Fixed variables (held strictly constant):** Dataset splits, `eval_hash`, preprocessing, prompt template wrapper, seed set, compute budget.

### 5. Present Concise Framing & Obtain Explicit Approval
Present the scope, competing hypotheses, variable table, and proposed next skill to the human. Wait for explicit approval.

### 6. Record Approved Hypotheses & Update State
Once approved, register each hypothesis on disk (which also registers `H-NNN` in `STATE.md`):
```bash
python scripts/melio.py finding add \
  --kind hypothesis \
  --status open \
  --claim "H1: <mechanism and falsifiable prediction>"

python scripts/melio.py finding add \
  --kind hypothesis \
  --status open \
  --claim "H2: <competing mechanism and falsifiable prediction>"
```
Record the framing decision if helpful (`--kind decision --status open`).

## Rationalization Table

| Excuse | Reality |
|---|---|
| "The user already told me what to try, so I only need one hypothesis." | Single-hypothesis testing breeds confirmation bias. Always articulate at least one competing explanation (including the null / confound hypothesis). |
| "This is obviously a small tweak—call it a Probe so we can start immediately." | Calling a multi-run or pipeline change a Probe hides ungrounded metrics and unfixed variables. Match scope to real blast radius; ratchet up when surprised. |
| "We tried something similar before, maybe it will work now without checking `FINDINGS.md`." | Retracted or rejected directions cost full cycles when forgotten. Read `finding list` first and state what changed before retrying. |
| "I'll adjust LR, batch size, and augmentation together to save time." | Mixing scientific and nuisance variables makes both wins and losses uninterpretable. Classify variables up front and hold fixed variables constant. |
| "I'll write the code now and confirm the framing while it runs." | Starting compute before approval violates the Hard Gate and anchors both you and the user to sunk cost. |

## State Transition

- Enter `frame`:
  ```bash
  python scripts/melio.py state set --stage frame --scope <probe|study|campaign> --next "Present framing and wait for human approval."
  ```
- After human approval:
  - For **Campaign** (or ungrounded **Study**): transition to `ground`:
    ```bash
    python scripts/melio.py state set --stage ground --scope <study|campaign> --next "Audit datasets/overlap, calibrate metric, lock eval_hash, write spec."
    ```
  - For already-grounded **Study** or **Probe** with locked `eval_hash`: transition to `iterate`:
    ```bash
    python scripts/melio.py state set --stage iterate --scope <probe|study> --next "Execute approved single-variable probe/study."
    ```
