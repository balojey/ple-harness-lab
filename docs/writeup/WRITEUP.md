# alexandria — verification-first agent harness: .370→.538 on 8 Kimi tasks, .656 on 14 Neon tasks

**Commit**: `20f33426a01e5cb13d1e3ecfef4cc073cd03f702` · **Entry**: `balojey/alexandria-ple` (public) · **Model**: `google-cloud/gemini-4-neon` · **Dev mean**: `0.656140` over the **14** Neon dev tasks completed (remaining 15 tasks were not run within budget and are excluded, not scored as zero)

---

## 1. What the harness is

Alexandria is a **seven-session verification harness**, not a longer prompt. `serve.py` accepts the evaluator's WebSocket task, and `task-tools.ts` routes Pi's `read`, `write`, `edit`, `bash` and every task MCP server (Word/Excel/PDF/email/CAD) into the isolated task container through `taskbridge.Relay`; tools never run in the serve container and the only outbound network path is the model endpoint. Pi supplies the tool loop, streaming, retries and compaction; our code (`harness.py`, frozen v19 `928a80e`, final entry `20f3342`) supplies the workflow, prompts, scope restrictions and time policy.

Every task runs: **one initial solve session** (build every deliverable early), **two fresh-context VERIFY audits**, then **INTEGRITY → GEOMETRY → ANALYSIS → REGISTER**. The freshness is deliberate: the audits do not inherit the first session's mistakes. Each later pass has a narrow legal edit surface so it cannot silently break another artifact: GEOMETRY edits only geometry/set-out rows; ANALYSIS edits only reported analysis scalars after re-opening the clause that defines each scalar (which lines count, direction/amplification, displacement datum); REGISTER edits only the constraint sheet (recall/precision, preserving valid rows); INTEGRITY only schema/count/citation repairs. VERIFY must list every constraint family and its governing document, open that source, and check every load case rather than trust the package's own self-check. Prompts also enforce time discipline: stop 90 s before the six-hour cutoff and skip any pass with under 1,200 s left, preventing a solver loop from starving final packaging.

This division is the intervention, not the model list. The fresh audit session alone lifted wind-diaphragm from .154 to .257 (baseline run `alexandria-kimi-k3-1-20261215-123714`, commit `54b8d4d`; v4 run `alexandria-kimi-k3-1-20261216-004813`, commit `1277ee1`), and the same eight-task Kimi slice rose .370→.538 from v4 to v19 (commit `89717b8`). Figure 1 shows where the harness sits and which decisions are ours.

![Figure 1 — architecture and harness decisions](https://raw.githubusercontent.com/balojey/ple-harness-lab/master/docs/writeup/figures/architecture.svg)

**Figure 1.** Evaluator WebSocket, serve container, task container and model proxy; harness-owned verification passes are highlighted in green.

## 2. Insight and failure analysis

Across all logged dev runs (including early pilot screens), 49 failures were diagnosed with the frozen taxonomy (`evidence/data/labels.csv`); the model-mix comparison in §4 focuses on Kimi and Neon. **47 process failures** dominate: `scope_miss` (29), `premature_done` (17), and `tool_misuse` (1); only 2 are `arithmetic_error` (Figure 3). This is not primarily a numerical-reasoning problem: agents stop early, skip part of the ask, or submit a package that was never tested against the named governing source.

![Figure 3 — dev-set failure breakdown by department and label](https://raw.githubusercontent.com/balojey/ple-harness-lab/master/docs/writeup/figures/failures.svg)

**Figure 3.** Labelled dev failures by engineering department and label, generated from `evidence/data/labels.csv`.

- **Premature done (17; e.g. Civil 6, Structural 8).** Template run `alexandria-20261210-162157` (commit `b30d910`) sent a literal `[tool call]` as the foundation-strategy final message and no deliverables, and ended the wind-diaphragm run mid-plan; early Kimi runs did the same (`alexandria-kimi-k3-1-20261215-161428`, commit `54b8d4d`, final message “I am building the calculation engine…”).
- **Scope miss (29; Structural 16, Mechanical 6, Electrical 3, Civil 4).** A Kimi foundation run produced a valid package with mean_p .883 and register 1.0/1.0 but missed the final hard-compliance families, so its objective credit was zero and the score only .353 (run `alexandria-kimi-k3-1-20261216-162000-2`, commit `7b8d983`). Most failures are missing parts of the requested evidence or unverified hard constraints rather than wrong arithmetic.
- **Arithmetic/schema errors (2 + 1).** The two arithmetic labels are roof-deck runs where a narrow repair introduced collateral errors: v24 reported gravity 227.48 vs re-derived 158.2 psf and governing scenario S04 vs S08 (run `alexandria-kimi-k3-1-20261222-085852`, commit `47ac5dc`, score .329); the frozen replay reported H19 Z03 uplift 32.3 vs 26.83 psf and S07 S02 vs S08 (run `alexandria-kimi-k3-1-20261223-145727`, commit `47bbf27`, score .271). The one remaining label is `tool_misuse`; process/format failures dominate.

**Controlled ablation.** On the wind flagship, adding one fresh audit session lifted the score from .154 to .257 (+.103) for the same task (baseline run `alexandria-kimi-k3-1-20261215-123714`, commit `54b8d4d`; v4 run `alexandria-kimi-k3-1-20261216-004813`, commit `1277ee1`). Scaling that prompt through the 8-task slice gave .210→.370 (v4 commit `1277ee1`; baseline run list `20261215-*`). The full ladder on the same eight tasks was .370 (v4), .441 (v16, `8a27846`), .538 (v19, `89717b8`), and .487 (v21 frozen, `47bbf27`). **What did not work:** adding a definition-check pass in v21 helped targeted tasks (roof .343, run `alexandria-kimi-k3-1-20261221-143928`, commit `b1d7617`; foundation .420, run `alexandria-kimi-k3-1-20261222-112943`, commit `47bbf27`) but lost the full-8 comparison to v19, so we froze v19. Exhaustive all-alternative optimization in v25 spent 5 h 58 min and 325.1M input tokens on foundation for .331 vs v21 .420 (run `alexandria-kimi-k3-1-20261222-125919`, commit `19785a0`): more budget made the package worse, not better.

## 3. Engineering reasoning

Walk through `roof-deck-design` with the best valid v21 run (`alexandria-kimi-k3-1-20261221-143928`, commit `b1d7617`, score .342857). A licensed structural engineer would read the roof plan and load criteria, establish the chord lines (the two boundary lines parallel to the diaphragm span) and uplift combination from the cited codes, size every member, then check the schedule against the calculation model before issuing the package. Our agent did the calculation and produced a valid DXF, workbook, register and narrative, but took shortcuts at exactly the definition-and-self-check steps:

| Step | Licensed engineer | Our agent | Gap |
|---|---|---|---|
| Read the ask | Reads roof plan, load criteria and report definitions first | Builds a Python analysis model and package early | Good coverage, weak definition lock |
| Governing clause | Applies the named chord/uplift clauses exactly | Uses convenient perimeter/edge maximum and misses the 0.9D resistance term | H05 chord and H19 uplift fail |
| Sizing / calculation | Sizes member/deck design and checks all load cases | Produces a coherent design with feasible objective components | Core arithmetic works |
| Self-check | Cross-checks reported numbers against the criteria definitions and code clauses | Two audits + narrow passes catch format/DXF issues but not every definition | Residual hard-family misses |
| Deliverable | Issues one consistent package with traceable register rows | Delivers DXF/XLSX/PDF/register; register precision .979, 141 rows | Last-mile semantics fail |

Concretely, v21 reported chord forces of 14.17 vs 8.0 kip (S05), 16.90 vs 24.2 kip (S06), and 28.82 vs 14.0 kip (S07/S10), and ZS uplift demand 74.2 vs 67.92 psf; the grader recorded `feasible_all=False`, capping the score at .343 (same run, commit `b1d7617`). Narrow fix passes v22/v23/v24 did clear those individual quantities in some runs but re-derived other schedule values inconsistently (v23 .271, commit `3a005e6`; v24 .329, commit `47ac5dc`). The missing engineering skill is not code generation; it is verifying which geometric lines and load terms a reported scalar actually represents before packaging.

## 4. Cross-model generalizability

We deliberately kept the model mix to **two**: Kimi K3.1 was our affordable dev proxy on AWS Bedrock for the whole harness ladder; Gemini 4 Neon was reserved for the final declared-model run because it tops the PLE leaderboard, and it delivered strongly on the tasks we could afford. (Earlier cheap probes with other models scored near zero and were dropped from the comparison.) All Kimi rows are dev-only local runs; Neon artifacts use the declared model (local rubric judge Neon/3.8 Flash; hidden evaluation uses the organizers' judge).

| Model / harness | Mean | Tasks | Evidence |
|---|---:|---:|---|
| Kimi K3.1 v4 (`1277ee1`) | .3699 | 8 | `alexandria-kimi-k3-1-20261215-123714`, `alexandria-kimi-k3-1-20261216-004813` and 8-task ledger |
| Kimi K3.1 v16 (`8a27846`) | .4414 | 8 (7 measured + v7 foundation) | `alexandria-kimi-k3-1-20261218-115349`, `alexandria-kimi-k3-1-20261220-194036` |
| Kimi K3.1 v19 (`89717b8`) | **.5381** | 8 | `alexandria-kimi-k3-1-20261221-085953`, `alexandria-kimi-k3-1-20261221-085955`, `alexandria-kimi-k3-1-20261223-155820` |
| Kimi K3.1 v21 frozen (`47bbf27`) | .4866 | 8 | `alexandria-kimi-k3-1-20261221-143928`, `alexandria-kimi-k3-1-20261223-094355`, `alexandria-kimi-k3-1-20261223-122743`, `alexandria-kimi-k3-1-20261223-132448`, `alexandria-kimi-k3-1-20261223-145727` |
| Template baseline (`6ab05b9`) | .4912 | 29 | `tpl-baseline` |
| **Gemini 4 Neon v19 + vision (`928a80e`; entry `20f3342`)** | **.656140 over 14 completed** (15 unrun excluded) | 14 | Neon queue runs `alexandria-20261225-210832`, `alexandria-20261226-122638`, `alexandria-20261227-024750` |

- **Kimi ladder:** the audit/register/analysis work raised the 8-task mean from .370 (v4) → .441 (v16) → **.538 (v19)**, before v21’s extra definition pass slipped to .487; v19 was therefore frozen for the final run (`1277ee1`→`89717b8`).
- **Neon final:** the same frozen v19 harness produced **14 valid artifacts with mean .656140** — including two perfect 1.000 results (data-center `alexandria-20261225-210832`, backfeed `alexandria-20261226-122638`, commit `928a80e`). GCP billing suspended Vertex calls before the remaining 15 tasks could run; our reported Neon mean covers the 14 completed tasks and excludes the unrun tasks rather than penalizing them as zeros.
- **What transferred:** the verification passes raised hard-constraint and register compliance on both models; v21’s definition pass helped roof/foundation yet hurt lv, so overfitting one flagship was a real risk. On the three tasks both models ran, Neon matched Kimi’s 1.000 data-center result and split the two rubric tasks (Neon .325/.439 vs Kimi v19 .870/.305 on runs `alexandria-20261225-221245`/`alexandria-20261225-235749` vs `alexandria-kimi-k3-1-20261223-155820`, commit `89717b8`), partly reflecting different judges.
**Same-task overlap (only three tasks ran on both models):**

| Task | Kimi v19 (`89717b8`) | Neon (`928a80e` / `20f3342`) | Note |
|---|---:|---:|---|
| data-center-site-model | 1.000 (`alexandria-kimi-k3-1-20261223-155820`) | 1.000 (`alexandria-20261225-210832`) | deterministic checks; exact agreement |
| solar-supplemental-review | .870 (`alexandria-kimi-k3-1-20261223-155820`) | .325 (`alexandria-20261225-221245`) | rubric judge differs (Kimi vs Neon) |
| les-mesh-resolution | .305 (`alexandria-kimi-k3-1-20261223-155820`) | .439 (`alexandria-20261225-235749`) | rubric judge differs |
| **mean of overlap** | **.725** | **.588** | different judges; not a controlled A/B |

- **Stability:** same-commit repeated roof replays ranged .271–.343 (runs `alexandria-kimi-k3-1-20261221-143928` and `alexandria-kimi-k3-1-20261223-145727`, commit `47bbf27`), so single-run deltas below ~.05 are noise; the frozen v19 replay raced ahead on checks tasks but not on every rubric task.

## 5. Efficiency and scaling

![Figure 2 — score vs cost](https://raw.githubusercontent.com/balojey/ple-harness-lab/master/docs/writeup/figures/score-vs-cost.svg)

**Figure 2.** Kimi K3.1 dev-run score vs token budget, generated by the ledger (`figures/score-vs-cost.svg`); log token axis because the local Kimi proxy has no published price in `prices.json`.

- **Plateau:** on the 8-task Kimi ladder the best score was .538 at v19 (`89717b8`), reached after adding the register-completeness pass; v21’s extra definition pass spent similar tokens for .487 (`47bbf27`). On Neon, the 14 valid artifacts sum to **~$147.78** at list rates — about **$10.56 per completed task** — before the $100 threshold/outstanding balance blocked Vertex calls. All rows below are commit `928a80e` / entry `20f3342`:

| Run | Task | Score | Est. list cost |
|---|---|---:|---:|
| `alexandria-20261226-122638` | backfeed-energization-reply | 1.000 | $9.73 |
| `alexandria-20261225-210832` | data-center-site-model | 1.000 | $8.11 |
| `alexandria-20261226-160137` | landscape-sheet-revision | .961 | $13.67 |
| `alexandria-20261227-024750` | pre-application-capacity-response | .846 | $10.46 |
| `alexandria-20261226-140749` | permission-to-operate-memo | .750 | $9.30 |
| `alexandria-20261226-232728` | emergency-spillway-check | .703 | $12.50 |
| `alexandria-20261226-150955` | fire-test-validation-memo | .644 | $9.81 |
| `alexandria-20261226-164942` | fill-compaction-acceptance | .602 | $8.10 |
| `alexandria-20261226-203524` | engineers-estimate-check | .543 | $8.56 |
| `alexandria-20261227-004123` | fire-solve-convergence | .535 | $10.48 |
| `alexandria-20261227-014833` | shoring-design-verification | .451 | $15.05 |
| `alexandria-20261225-235749` | les-mesh-resolution | .439 | $9.21 |
| `alexandria-20261226-215740` | footing-settlement-verification | .387 | $13.47 |
| `alexandria-20261225-221245` | solar-supplemental-review | .325 | $9.32 |
- **Where extra budget did nothing:** v25 spent 5 h 58 min / 325.1M input tokens for .331 on foundation vs v21 .420 at 108.8M input tokens (runs `alexandria-kimi-k3-1-20261222-125919` commit `19785a0` vs `alexandria-kimi-k3-1-20261222-112943` commit `47bbf27`); the extra runs did not lift the plateau. Roof v22–v24 likewise traded one family for another without raising the .343 ceiling (`alexandria-kimi-k3-1-20261221-165901`, commit `8cd950a`, .314; `alexandria-kimi-k3-1-20261221-222343`, commit `3a005e6`, .271; `alexandria-kimi-k3-1-20261222-085852`, commit `47ac5dc`, .329).
- **Headroom:** our committed Neon mean is **.656140 over the 14 tasks we could afford**; the remaining **15 unrun tasks** are excluded from the reported mean. Hard-family feasibility on roof/foundation and the unrun tasks are the next gains, not larger prompts. A cheaper run would first fix the register/definition checks and stop before exhaustive optimization; further gains need budget and more independent task validation, not more tokens per pass.
