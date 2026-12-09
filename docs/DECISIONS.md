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
- **Result**: not yet run — blocked on Docker + uv + proxy (see RUNBOOK §0).
- **Verdict**: open. The per-task baseline is already in
  `docs/writeup/figures/failures.md`: 14 of 29 tasks score below 0.5, with four
  at exactly 0.000 (`data-hall-mep-routing`, `data-hall-mep-routing-offset`,
  `foundation-strategy`, `solar-witness-test-package`). Those four are the first
  thing to read end to end.
