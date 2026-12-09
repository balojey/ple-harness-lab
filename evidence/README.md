# evidence/

The experiment log. Everything the Stage 1 writeup needs, collected as we go
instead of reconstructed at the end.

```
ledger.py      ingest runs, label failures, generate figures, check readiness
taxonomy.json  the 8 frozen failure labels (and what each one means)
prices.json    USD per 1M tokens per model — fill before citing costs
data/runs.csv  one row per dev-set run: score, model, commit, tokens, cost, tag
data/tasks.csv one row per task per run: score, domain, grading, tokens, cost
data/labels.csv failure labels: run + task -> label, group, note
```

## The four artifacts

| Artifact | Written by | Gives the writeup |
|---|---|---|
| Run ledger (`data/runs.csv`, `data/tasks.csv`) | `ledger.py ingest` | scoring table, ablations, score-vs-cost curve, reproducibility record |
| Failure labels (`data/labels.csv`) | `ledger.py label` | the failure breakdown figure and the failure taxonomy |
| Decision log (`docs/DECISIONS.md`) | a human, at the time | controlled ablations and dead ends |
| Trace archive (`ple/runs/*/`, `harness/artifacts/*/trajectory.json`) | `eval/run.py` | quotable agent trajectories, pass and fail |

Only the labels and the decision log need a human. The rest is mechanical, which
is the point: numbers that are typed by hand eventually get typed wrong.

## Commands

```bash
./evidence/ledger.py ingest --all                    # after every dev run
./evidence/ledger.py tag  <run-id> "+unit-checker"   # name the experiment
./evidence/ledger.py note <run-id> "hypothesis: ..."
./evidence/ledger.py label <task> <run-id> <label> --note "what the trace shows"
./evidence/ledger.py report                          # figures/*.md + .svg
./evidence/ledger.py status                          # rubric checklist
```

## Rules the tool enforces

- **No prices, no cost.** A model with a `null` price gets `—`, never a guessed
  number. Fill `prices.json` the day you start running.
- **Eight labels only.** If a failure fits none of them, that is a finding about
  the taxonomy; do not add a ninth label mid-competition.
- **Upsert, not append.** Re-ingesting a run replaces its rows but keeps its tag
  and note, so a run interrupted and resumed does not appear twice.
- **Standard library only.** Runs on the system Python; it does not need the
  kit's Python 3.12 or a venv.

## Where the numbers come from

`ledger.py ingest` reads `ple/runs/<run>/results.json` — written by
`eval/run.py`, one entry per task with `score`, `measured`, `status`, `seconds`
and `tokens {input, cache, output}`. Commit SHA and dirty state come from
`harness/artifacts/manifest.json`, which the exporter writes at the end of a
run. Nothing is scraped from the console.

`ledger.py baseline` bootstraps the template's committed `artifacts/` as
`tpl-baseline` (29 tasks, mean **0.491**, no token counts). That is the number
every later run is compared against.
