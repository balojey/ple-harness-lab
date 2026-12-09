# PLE harness competition workspace

Working directory for **Google – Agent Harness on Physical-Engineering's Last
Exam** (Kaggle, deadline 5 Jan 2027, $400K).

| Path | What it is |
|---|---|
| `ple/` | upstream competition repo — kit, eval runner, sample submissions (clone) |
| `harness/` | our entry, its own git repo (cloned from `submission-template`) |
| `evidence/` | ledger that turns dev runs into the writeup's figures |
| `docs/` | runbook, decision log, writeup skeleton |

Start with **`AGENTS.md`** (how we work, hard rules, timeline), then
`docs/RUNBOOK.md` (every command), then `harness/AGENTS.md` (entry mechanics —
authoritative).

Fastest orientation:

```bash
./x status     # what is missing and the next action
./x            # list every command
```

The baseline to beat is **0.491** on the 29 public dev tasks (the template's
committed artifacts, Pi on Claude Opus 5.5). Stage 2 requires a mean of at least
0.138 just to reach the prize frontier; the organisers' best published score is
0.507.
