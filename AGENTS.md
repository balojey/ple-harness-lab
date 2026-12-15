# AGENTS.md — PLE harness competition workspace

Instructions for any coding agent working in this directory. Read this file
completely before changing anything.

The competition: **Google – Agent Harness on Physical-Engineering's Last Exam**
(Kaggle, 9 Nov 2026 – 5 Jan 2027, $400K, top 3). We build an *agent harness* —
the server that drives a fixed model through real structural, civil, electrical
and mechanical engineering tasks. The model is given; the harness is the work.

---

## 1. Map of the workspace

```
ple/                 upstream competition repo (google-research/ple) — kit, eval runner, samples
  runs/              every eval/run.py output: results.json + trials + judge logs (do not edit)
  eval/dev_set.yaml  the 29 public dev tasks: id, domain, grading mode
harness/             OUR ENTRY — a separate git repo, cloned from submission-template
  submission.yaml    entry name, model_api, install/serve commands
  harness.py         the agent loop (Pi on Claude Opus 5.5 to start)
  serve.py           WebSocket server started per task
  artifacts/         the graded dev-set output of the last run — regenerate, never hand-edit
  AGENTS.md          AUTHORITATIVE rules for entry mechanics, fair play, submission. Read it.
evidence/            the experiment log that becomes the writeup
  ledger.py          ingests runs -> CSV, generates the three required figures
  taxonomy.json      the 8 frozen failure labels
  prices.json        per-model token prices (fill before citing costs)
  data/*.csv         runs, per-task rows, failure labels
docs/
  RUNBOOK.md         every command, in order
  DECISIONS.md       dated log: what changed, expected effect, measured result
  writeup/WRITEUP.md the submission writeup skeleton, mapped to the rubric
  writeup/figures/   generated — do not edit by hand
```

---

## 2. Authority order

When two sources disagree, the more specific wins:

1. `harness/AGENTS.md` — entry mechanics, fair play, submission protocol
2. `ple/docs/*.md` — protocol, artifacts, models, rules (the actual spec)
3. This file — how *we* work and what we record
4. Anything you remember from training — never trust it over the above

**For the model roster, the binary beats all four:** `uv run python -m kit
models` (and `kit validate`) is the only list that matters. On 2026-12-10 the
docs disagreed with it — the template's AGENTS.md listed 13 models and the kit
accepted 11, refusing Qwen3/DeepSeek/Kimi/MiniMax. See `docs/DECISIONS.md` D004.
Never plan around a model you have not seen `kit validate` accept.

Never invent a flag, a file format, or a score. If you are unsure, read the spec
or run the tool with `--help`.

---

## 3. Hard rules

**Fair play (disqualifying if broken).**
- The harness must not read `artifacts/`, git history, or the network to recover
  answers. `artifacts/` is stripped from the build for exactly this reason.
- No web search, no external APIs, no hosted provider tools (Gemini search/code
  execution, Claude web fetch, OpenAI hosted tools). The egress proxy blocks
  them and returns 400.
- No API keys in the repo, ever. `.env` only, and it never gets committed.
- Do not hard-code dev-set answers. Stage 2 re-runs a random dev sample live and
  disqualifies entries that fail reproducibility.

**Evidence discipline (this is the part teams skip and lose points on).**
- Every number quoted in the writeup must be traceable to a run in `ple/runs/`
  and a commit SHA. If you cannot cite it, do not claim it.
- Commit *before* starting a run, so the run carries a clean SHA. A run from a
  dirty tree is not evidence.
- When you change the harness, write a `docs/DECISIONS.md` entry **first**
  (hypothesis + expected direction), then run, then record what actually
  happened — including "no change" and "got worse". Negative results are 25
  points of the rubric and only exist if written down at the time.
- Label failures with `ledger.py label` when you diagnose them, not later.

**Engineering discipline.**
- The logging system is a thin wrapper. If a change to `evidence/` exceeds ~100
  lines or an afternoon, it is overbuilt and is stealing time from the harness.
- Do not commit `ple/runs/` to any repo; it is large and local. The derived CSVs
  in `evidence/data/` are the versioned record.
- `artifacts/` is generated. Never edit it by hand; regenerate with a full
  dev-set run.

---

## 4. The loop

```bash
./x status                 # what is missing, and the next action
./x check                  # kit check: does the entry still build and serve?
./x task wind-diaphragm-shear   # iterate on one dev task (fast)
./x dev                    # full 29-task dev set -> artifacts/ + ple/runs/, ingested
./x figures                # regenerate docs/writeup/figures/*
./x wc                     # writeup word count against the 2,000 cap
cd harness && git add -A && git commit -m "..."   # commit harness + artifacts together
```

`./x` is a bash dispatcher; this machine has no `make` and no need for one.
`./x dev` takes hours: 6-hour cap per task, 29 tasks, parallel containers. Start
it deliberately, not casually.

---

## 5. What "done" means

| Stage | Definition of done |
|---|---|
| Entry works | `kit check` prints `ready to submit` |
| Scoreable | full dev run, `artifacts/` committed, `ledger.py status` shows no dirty runs |
| Stage 1 writeup | 5 sections drafted, ≤2,000 words, 3 figures generated, every claim cites a run id + SHA |
| Stage 2 ready | one `model_api` chosen and committed, dev artifacts regenerated with that model, cross-model table filled |

Stage 1 is a **qualification gate** (top 100 advance, judged on the writeup).
Final ranking is Stage 2 mean score on 56 hidden tasks, on the performance-cost
Pareto frontier, with a floor of 0.138. Both stages matter; the writeup is what
gets us into the one that pays.

---

## 5b. Flagship protocol (D013)

Once the 8-task baseline is complete, pick one flagship task (prefer a `checks`
task with headroom and a detailed verifier). Substantial harness changes run on
the flagship only; after up to three that help there, run the other seven to
check the gains generalise. One change at a time, record every cycle, and treat
a flagship-only gain as a warning that we tuned to the flagship.

---

## 6. Timeline — 27 days, not nine weeks

Today is 9 Dec 2026. The deadline is **5 Jan 2027 23:59 UTC**. The competition
opened 9 Nov, so we have already lost the first month; plan against the real
calendar, not the one in the organisers' announcement.

| Days | Work | Gate |
|---|---|---|
| 1–2 | Docker + uv + HF token + proxy up. Reproduce the template's **0.491** and ingest it. Read one full trajectory end to end. | `kit check` passes, one clean run in the ledger |
| 3–5 | Harness v1 on a fixed 8-task subset (2 per discipline). One change at a time, tagged. | first tagged ablation with a measured delta |
| 6–13 | Iterate on the subset. Full dev run every third experiment. Label failures as diagnosed. | ≥3 labelled experiments, no dirty runs |
| 14–17 | **Cross-model sweep**: 29 tasks × ≥2 models, same commit. | `cross-model.md` has ≥2 columns |
| 18–20 | **Efficiency sweep**: same harness, 3 budgets → plateau. Freeze code. | `score-vs-cost.svg` exists |
| 21–25 | Writeup from the ledger. 5 sections, ≤2,000 words, 3 figures. | every claim cites run id + SHA |
| 26–27 | Submission hygiene, final full run with the committed `model_api`, submit. | `ready to submit` + submitted |

The cross-model and efficiency sweeps are days 14–20 **because they cannot be
reconstructed at the end** — they are 35 rubric points and they need the clock.
If something slips, cut harness ambition, not those two.

---

## 7. Anti-patterns we have already agreed not to do

- Building an experiment platform before a harness that beats 0.491.
- Quoting a score without a run id and SHA.
- "It felt better" instead of a controlled A/B on the same tasks.
- Writing the writeup in week 7 from memory and trying to reconstruct costs.
- Adding a 9th failure label instead of accepting that one failure did not fit.
- Committing a run from a dirty tree, then being unable to reproduce it.
