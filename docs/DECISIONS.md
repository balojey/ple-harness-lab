# Decision log

Append-only. One entry per experiment, written **before** the run when possible.
This file is the source of the writeup's "controlled ablations" and "ideas that
failed" — two things the rubric pays for and memory cannot supply.

Rules:

- Number entries `D001`, `D002`, … Never renumber or delete. If a decision is
  reversed, add a new entry that supersedes it.
- Record the commit SHA of the harness **before** the run and the run id after.
- State the hypothesis as a direction ("this should raise structural scores"),
  not a wish ("this should be better").
- A result of "no change" or "worse" is a result. Write it down.

Template:

```markdown
## D0NN — <short name> — <YYYY-MM-DD>

- **Commit**: <40-char sha>   **Run**: `harness-<timestamp>`   **Tag**: `+<name>`
- **Change**: what changed in the harness.
- **Hypothesis**: what should move, in which direction, and why.
- **Tasks**: which dev subset (or all 29).
- **Result**: dev mean A → B; per-domain breakdown; cost/tokens delta.
- **Verdict**: kept / reverted / inconclusive. What it taught us.
```

---

## D001 — Adopt the PLE workspace and the evidence ledger — 2026-12-09

- **Commit**: workspace only (no harness change)   **Run**: none
- **Change**: cloned `google-research/ple` (`5cf736f`) as the kit/eval source and
  `physical-engineerings-last-exam/submission-template` as `harness/`; added
  `evidence/` (ledger, taxonomy, prices), `docs/`, `AGENTS.md`.
- **Hypothesis**: ingesting runs mechanically, from day one, is what makes the
  Stage 1 writeup (100 points) claimable instead of reconstructed.
- **Tasks**: —
- **Result**: the ledger bootstrapped the template's committed artifacts as
  `tpl-baseline`: **29/29 tasks, dev mean 0.491**, model
  `google-cloud/claude-opus-5-5`, harness commit `6ab05b9`.
- **Verdict**: kept. 0.491 is the number to beat. For reference, the organisers'
  benchmark has the best model on its native harness at 0.507 (Gemini 4 Neon), so
  the template starts close to the frontier and a naive rewrite will lose.

## D002 — Baseline facts to verify on our own hardware — 2026-12-09

- **Commit**: `tpl-baseline` artifacts   **Run**: `tpl-baseline` (no tokens)
- **Change**: none; establishing what the starting point actually is.
- **Hypothesis**: our reproduction should land within a few points of 0.491. A
  large gap means an environment difference (task dataset revision, judge model,
  Docker version), not a harness difference — investigate before tuning.
- **Tasks**: all 29.
- **Result**: not yet reproduced on our hardware — blocked on Docker socket
  permissions (RUNBOOK §0). A free forensic pass over the committed artifacts
  already yields two confident diagnoses without running anything:
  - `foundation-strategy` (0.000, `checks-judge`, reads `submission.zip` from two
    paths): **zero deliverable files**, and `final_message.md` is the literal
    string `[tool call]`. The harness sent `done` while the model was mid-tool-call
    and never wrote the deliverable.
  - `solar-witness-test-package` (0.000, `rubric`): **zero deliverable files**,
    final message ends at *"Now the case tracking in OpenProject. Let me check API
    access."* The agent drifted out of the engineering task into project tracking
    and never produced the memo.
  - `data-hall-mep-routing` and `-offset` (0.000, `checks`): the `solution.py`
    deliverable **is** present — 758 and ~1200 lines of geometry **hardcoded from
    the drawings** ("the PNG sheets are never opened", hash-derived GUIDs), a
    different file per seed. The agent reports "my own checks all pass… the
    grader itself wasn't available". Both seeds still score 0, so its private
    model of the acceptance criteria is wrong. Cause not yet established: needs
    the 3.3 MB trajectory in `harness/artifacts/data-hall-mep-routing/`.
- **Verdict**: two of the four zeros are **process** failures, not domain
  failures — that is the headline the rubric pays for, and it cost $0 to find.
  Both are labelled `premature_done` in the ledger.

## D003 — Refuse to send `done` on a dangling tool call — 2026-12-09

- **Commit**: not yet written   **Run**: pending   **Tag**: `+no-dangling-done`
- **Change**: in the harness loop, when the model's turn ends with an
  unterminated/parse-failed tool call (or an empty assistant message), continue
  the turn instead of sending `done`; and refuse to send `done` when no
  deliverable path has been written.
- **Hypothesis**: recovers `foundation-strategy` from 0.000 to something
  non-zero, and any other task where the message ends in `[tool call]`. Should
  be neutral-to-positive elsewhere; if the dev mean drops, the check is too
  aggressive (a task may legitimately have no file deliverable — see `rubric`
  tasks whose deliverable is the memo).
- **Tasks**: all 29, plus `foundation-strategy` alone for the fast loop.
- **Result**: pending — cannot run until Docker works.
- **Verdict**: open. This is the first harness change to test, because it is a
  pure process bug with a quoted trace, not a modelling guess.
