# PLE Harness Lab

Working repository for the **Physical-Engineering's Last Exam** harness competition
(Google, on Kaggle): build an agent harness that solves real structural, civil,
electrical and mechanical engineering tasks with a fixed model.

This repo is the **lab notebook and tooling**: the experiment ledger that turns dev
runs into the required writeup, the local model stack, and the decisions behind
them. The competition entry itself lives in a separate repository (`harness/`),
and the organisers' kit is cloned at `ple/`; both are gitignored here.

---

## The competition in one screen

| | |
|---|---|
| **What you submit** | A GitHub commit containing your **harness** (a WebSocket server that drives a model through a task), a `submission.yaml` naming one sponsored model, and `artifacts/` from the 29 public dev tasks |
| **Models** | 11 Google-sponsored `google-cloud/<id>` models only; Google supplies the key at evaluation time, so Stage 2 costs nothing |
| **Tasks** | 85 expert-built tasks across 4 disciplines; 29 are public (`eval/dev_set.yaml`), 56 are hidden |
| **Grading** | 12 `checks` (scripts), 14 `rubric` (LLM judge), 3 `checks-judge`; 6-hour agent limit per task; no internet in the task container |
| **Stage 1** | A ≤2,000-word writeup, 100 points, top 100 advance |
| **Stage 2** | 56 hidden tasks × 3 runs; ranked on the performance–cost Pareto frontier; floor of 0.138 to qualify for prizes |
| **Prizes** | $250K / $100K / $50K |
| **Deadline** | 5 January 2027, 23:59 UTC |

The writeup is not a story, it is a report over an experiment log: every claim must
trace to a run id and a commit SHA. That is why this repository exists.

---

## Quick start

```bash
./x                      # list every command
./x status               # rubric readiness: what is missing, and the next action
./x hf                   # can the token actually read the gated dev-set files?
./x proxy start          # local model proxy on :4000 (Bedrock)
./x check                # kit check: build + smoke-test the entry (needs Docker)
./x task wind-diaphragm-shear   # one dev task
./x dev                  # all 29, then ingest + regenerate the figures
./x figures              # rebuild docs/writeup/figures/*
```

Prerequisites (once): Docker, `uv`, `harbor==0.20.0`, a Hugging Face token for the
gated dataset, and AWS credentials for Bedrock. `docs/RUNBOOK.md` has the exact
commands and the machine-specific workarounds.

---

## What this repo contains

```
AGENTS.md              rules for humans and coding agents: fair play, evidence
                       discipline, the 27-day plan, anti-patterns
x                      one command dispatcher (no make required)
bedrock/
  proxy.yaml           LiteLLM config: the kit's model names served by Bedrock
  proxy.sh             start | stop | status | test
evidence/
  ledger.py            ingest runs -> CSV, label failures, generate figures,
                       report rubric readiness
  taxonomy.json        the 8 frozen failure labels, grouped
  prices.json          per-model token prices (null until filled; never guessed)
  data/*.csv           runs, per-task rows, failure labels
docs/
  RUNBOOK.md           every command, plus the snap-Docker failure chain
  DECISIONS.md         append-only log: hypothesis, change, measured result
  writeup/WRITEUP.md   the Stage 1 writeup skeleton, mapped to the rubric
  writeup/figures/     generated: scoreboard, score-vs-cost, failures, cross-model
scripts/
  run-dev.sh           run the dev set (sleep-inhibited, ingests on exit)
  run-dev-model.sh     run on a non-submittable Bedrock model (dev entry)
  prebuild-task-images.sh   build task images outside the kit's 60-min cap
  hf-check.py          prove the token can download, not just list
  kit-local-patch.sh   local-only patch for snap Docker (documented)
```

---

## The evidence pipeline

```
eval/run.py  ──>  ple/runs/<run>/results.json  ──>  ledger.py ingest
                   (score, tokens, seconds,              │
                    status per task)                     ▼
                                              evidence/data/{runs,tasks}.csv
                                                         │
   agent transcripts ──> ledger.py label ──> labels.csv  │
                                                         ▼
                          docs/writeup/figures/{scoreboard,score-vs-cost,
                                               failures,cross-model}.md
```

Three rules the tool enforces:

1. **No prices, no cost.** A model without a price gets `—`, never a guess.
2. **Eight labels only.** A failure that fits none is a finding about the taxonomy.
3. **Upsert, not append.** Re-ingesting a run replaces its rows, keeps its tag.

`./x status` turns all of it into a checklist: docker, token, dataset access, model
coverage, ablations, labels, prices, dirty runs, writeup length — each with the one
action that fixes it.

---

## The local model stack (Bedrock)

Stage 2 runs only `google-cloud/*` models, but development does not have to. The
proxy serves the kit's model names from Amazon Bedrock, so `submission.yaml` keeps
its `google-cloud/<id>` value and `MODEL_PROXY_URL` points at the proxy:

| Proxy name | Bedrock model | Role |
|---|---|---|
| `gpt-oss-120b` | `openai.gpt-oss-120b-1:0` | submission model: identical weights to the sponsored `google-cloud/gpt-oss-120b` |
| `kimi-k3.1` | `us.moonshotai.kimi-k3.1` | strongest available dev model (not submittable) |
| `qwen3-vl-235b` | `qwen.qwen3-vl-235b-a22b` | vision, for drawing-heavy tasks |
| `qwen3-next-80b`, `deepseek-v3.2` | same names | dev; both appear on the 13-model roster in the organisers' template |
| `minimax-m2.5`, `nemotron-super-120b`, `devstral-2-123b` | | alternatives |

Denied on the account used here (use-case forms or provider "legacy"): GPT-6/6.2,
GPT-5.5/5.6, Grok 4.7, GLM 5.4, Llama 4 Maverick.

**Roster warning.** The kit accepts 11 models; the organisers' `submission-template`
documentation lists 13. `kit validate` is authoritative — see `docs/DECISIONS.md`
D004. Never plan around a model you have not seen the kit accept.

---

## Results so far

Local dev set, judged by `kimi-k3.1` unless stated. **Not comparable to the
template's published 0.491**, which used Claude Opus 5.5 as judge.

| Run | Model | Tasks | Mean | Notes |
|---|---|---|---|---|
| `tpl-baseline` | `claude-opus-5-5` | 29 | **0.491** | the template's committed artifacts (Opus judge) |
| `alexandria-…-162157` | `gpt-oss-120b` | 2 | 0.000 | placeholder deliverables, 9 calls, 1 min |
| `alexandria-kimi-…` | `kimi-k3.1` | 2 | **0.222** | 448 calls, 116 min total, **25.4M input tokens** |

### Findings that matter

1. **The agent ships placeholders and declares done.** gpt-oss produced
   `submission.zip` in 60 seconds and its own summary admitted the worksheets were
   "populated with placeholder rows". Labelled `premature_done`.
2. **Capability dominates early.** Same harness, same judge, same two tasks:

   | task | gpt-oss-120b | kimi-k3.1 |
   |---|---|---|
   | `wind-diaphragm-shear` | 0.00 | **0.18** |
   | `foundation-strategy` | 0.00 | **0.27** |

   Kimi ran two optimiser scripts at ~175% CPU inside the task container; gpt-oss
   zipped placeholder spreadsheets in 60 seconds.
3. **Cost is dominated by re-reading.** 12.8M input tokens for one task means the
   prompt is resent almost whole on every call. Prompt caching and compaction are
   the biggest lever on both score-per-dollar and the 128k context ceiling.

---

## Machine notes (Ubuntu 21.04 + Docker from snap)

The snap sandbox broke four things, each fixed and documented in `RUNBOOK.md §0`:
socket group, build contexts in dot-directories, `/tmp` compose files, and
`--security-opt no-new-privileges` (which the snap cannot exec). The kit patch is
local only and reverts with `git -C ple checkout kit/stack.py`.

`./x status` reports the Docker daemon, not just the binary, because "docker is
installed" and "docker works" are different facts on this machine.

---

## Repositories

| Repo | What | Visibility |
|---|---|---|
| [balojey/ple-harness-lab](https://github.com/balojey/ple-harness-lab) | this lab: ledger, docs, scripts, Bedrock proxy | private |
| [balojey/alexandria-ple](https://github.com/balojey/alexandria-ple) | the competition entry (`alexandria`): `submission.yaml`, `serve.py`, `harness.py`, `artifacts/` | private + PLE-submission GitHub App, public at competition close |

The entry is a separate repo because the evaluator clones it, builds it, and
grades its `artifacts/`; the kit requires it to be the root of its own repository.

---

## Links

- Competition: <https://www.kaggle.com/competitions/physical-engineerings-last-exam>
- Benchmark: <https://ple-bench.com> · paper: arXiv 2610.30537
- Kit: <https://github.com/google-research/ple>
- Template: <https://github.com/physical-engineerings-last-exam/submission-template>
- Dev dataset: <https://huggingface.co/datasets/google/physical-engineerings-last-exam> (gated)
