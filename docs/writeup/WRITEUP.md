# alexandria — verification-first agent harness: .370→.538 on 8 Kimi tasks, .656 on 14 Neon tasks

**Commit**: `20f33426a01e5cb13d1e3ecfef4cc073cd03f702` · **Model**: `google-cloud/gemini-4-neon` · **Dev mean**: `0.316757` over 29 tasks (14 committed artifacts; 15 missing = 0; mean over the 14 is `0.656140`)

---

## 1. What the harness is

Alexandria is a WebSocket harness around the Pi coding agent (`serve.py` + `harness.py`, frozen at v19 `928a80e` plus Gemini 4 vision limits; final entry `20f3342`). A task arrives from the evaluator over the serve protocol; `task-tools.ts` maps every Pi tool (`read`, `write`, `edit`, `bash`) onto relay calls into an isolated task container, and task MCP servers are exposed through the same relay. The only outbound destination is the model endpoint (Gemini 4 Neon through the egress proxy).

The harness owns the workflow around Pi's agent loop: a bounded time budget (stop 90 s before the 6-hour limit; skip later passes below 1,200 s remaining), fresh-context verification sessions, and strict scope rules for each pass. After the initial solve session, two independent VERIFY audits list every constraint family, open its governing source and check/fix every load case. Then four narrow passes touch one artifact class each: INTEGRITY (format/parse/count/register citation checks), GEOMETRY (geometry schedule rows only), ANALYSIS (reported analysis scalars only, checking exact definitions and regenerating from the model), and REGISTER (constraint-register recall/precision only). Each pass is forbidden from editing other deliverables. This division of labour is ours; Pi supplies only the tool loop, streaming, retries and compaction.

![Figure 1 — architecture and harness decisions](https://raw.githubusercontent.com/balojey/ple-harness-lab/ded4fdfe578a13ee09aa74581b66b48b3a63c783/docs/writeup/figures/architecture.svg)

**Figure 1.** Evaluator WebSocket, serve container, task container and model proxy; harness-owned verification passes are highlighted in green.

## 2. Insight and failure analysis

Across the logged dev runs, 49 failures were diagnosed with the frozen taxonomy (`evidence/data/labels.csv`). **46 process failures** dominate: `scope_miss` (29) and `premature_done` (17); only 2 are `arithmetic_error` and 1 `tool_misuse` (Figure 3). This is not primarily a numerical-reasoning problem: agents stop early, skip part of the ask, or submit a package that was never tested against the named governing source.

![Figure 3 — dev-set failure breakdown by department and label](https://raw.githubusercontent.com/balojey/ple-harness-lab/ded4fdfe578a13ee09aa74581b66b48b3a63c783/docs/writeup/figures/failures.svg)

**Figure 3.** Labelled dev failures by engineering department and label, generated from `evidence/data/labels.csv`.

- **Premature done (17; e.g. Civil 6, Structural 8).** Template run `alexandria-20261210-162157` (commit `b30d910`) sent a literal `[tool call]` as the foundation-strategy final message and no deliverables, and ended the wind-diaphragm run mid-plan; early Kimi runs did the same (`alexandria-kimi-k3-1-20261215-161428`, commit `54b8d4d`, final message “I am building the calculation engine…”).
- **Scope miss (29; Structural 16, Mechanical 6, Electrical 3, Civil 4).** DeepSeek V3.2 on the lv-cable task produced a CSV instead of the required workbook and scored 0.091 (run `alexandria-deepseek-v3-2-20261217-101056-2`, commit `a2365f1`); most failures are missing parts of the requested evidence rather than wrong arithmetic.
- **Arithmetic/schema errors (2 + 1).** The two arithmetic labels are roof-deck runs where a narrow repair introduced collateral errors: v24 reported gravity 227.48 vs re-derived 158.2 psf and governing scenario S04 vs S08 (run `alexandria-kimi-k3-1-20261222-085852`, commit `47ac5dc`, score .329); the frozen replay reported H19 Z03 uplift 32.3 vs 26.83 psf and S07 S02 vs S08 (run `alexandria-kimi-k3-1-20261223-145727`, commit `47bbf27`, score .271). The one `tool_misuse` is DeepSeek emitting raw tool-call markup on heat-rejection (run `alexandria-deepseek-v3-2-20261217-104138`, commit `a2365f1`).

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

All Kimi/DeepSeek/Nova rows are dev-only local runs through the Bedrock proxy; final Neon artifacts use the declared model (local rubric judge Neon/3.8 Flash; the hidden evaluation uses the organizers' judge).

| Model / harness | Mean | Tasks | Evidence |
|---|---:|---:|---|
| Kimi K3.1 v4 (`1277ee1`) | .3699 | 8 | `alexandria-kimi-k3-1-20261215-123714`, `alexandria-kimi-k3-1-20261216-004813` and 8-task ledger |
| Kimi K3.1 v16 (`8a27846`) | .4414 | 8 (7 measured + v7 foundation) | `alexandria-kimi-k3-1-20261218-115349`, `alexandria-kimi-k3-1-20261220-194036` |
| Kimi K3.1 v19 (`89717b8`) | **.5381** | 8 | `alexandria-kimi-k3-1-20261221-085953`, `alexandria-kimi-k3-1-20261221-085955`, `alexandria-kimi-k3-1-20261223-155820` |
| Kimi K3.1 v21 frozen (`47bbf27`) | .4866 | 8 | `alexandria-kimi-k3-1-20261221-143928`, `alexandria-kimi-k3-1-20261223-094355`, `alexandria-kimi-k3-1-20261223-122743`, `alexandria-kimi-k3-1-20261223-132448`, `alexandria-kimi-k3-1-20261223-145727` |
| DeepSeek V3.2 (`a2365f1`) | .0175 | 8 | `alexandria-deepseek-v3-2-20261217-101056-2` etc. |
| Nova 2 Lite (`84d4922`) | .000 | 1 | `alexandria-nova-2-lite-20261217-114449` |
| Template baseline (`6ab05b9`) | .4912 | 29 | `tpl-baseline` |
| **Gemini 4 Neon v19 + vision (`928a80e`; entry `20f3342`)** | **.6561 over 14 committed** / .3168 over 29 | 14 | Neon queue runs `alexandria-20261225-210832`, `alexandria-20261226-122638`, `alexandria-20261227-024750` |

- **Helps every model:** the audit/multi-pass structure did not rescue DeepSeek or Nova; the same v4-style audit prompt scored .370 on Kimi over 8 tasks (representative run `alexandria-kimi-k3-1-20261216-004813`, commit `1277ee1`) and .0175 on DeepSeek over 8 tasks (best run `alexandria-deepseek-v3-2-20261217-101056-2`, .091, commit `a2365f1`), so model capability is a prerequisite for the harness gains. The verification passes help Kimi and Neon, but the large spread shows the harness is not model-independent.
- **Helps one model / task:** the definition pass helped v21 roof/foundation yet hurt lv, so v19 was frozen; this is a warning against overfitting one flagship.
- **Stability:** same-commit repeated roof replays ranged .271–.343 (runs `alexandria-kimi-k3-1-20261221-143928` and `alexandria-kimi-k3-1-20261223-145727`, commit `47bbf27`), so single-run deltas below ~.05 are noise; tasks scored 0 by every weak model are harness/task-fit limits, not arithmetic variance.
- **Neon budget:** billing stopped after 14 valid artifacts (403 outstanding balance) with 15 dev tasks missing; dev29 .3168 reflects those zeros, not 14-task quality.

## 5. Efficiency and scaling

![Figure 2 — score vs cost](https://raw.githubusercontent.com/balojey/ple-harness-lab/ded4fdfe578a13ee09aa74581b66b48b3a63c783/docs/writeup/figures/score-vs-cost.svg)

**Figure 2.** Score vs compute budget, generated by the ledger (`figures/score-vs-cost.svg`); token axis because local Kimi/DeepSeek runs have no published price in `prices.json`.

- **Plateau:** on the 8-task Kimi ladder the best score was .538 at v19 (`89717b8`), reached after adding the register-completeness pass; v21’s extra definition pass spent similar tokens for .487 (`47bbf27`). On Neon, the 14 valid artifacts sum to **~$147.78** at list rates (e.g. data-center $8.11, run `alexandria-20261225-210832`; backfeed $9.73, run `alexandria-20261226-122638`; landscape $13.67, run `alexandria-20261226-160137`, commit `928a80e`), about $10.6 per completed task; the run halted when the $100 threshold/outstanding balance blocked Vertex calls.
- **Where extra budget did nothing:** v25 spent 5 h 58 min / 325.1M input tokens for .331 on foundation vs v21 .420 at 108.8M input tokens (runs `alexandria-kimi-k3-1-20261222-125919` commit `19785a0` vs `alexandria-kimi-k3-1-20261222-112943` commit `47bbf27`); the extra runs did not lift the plateau. Roof v22–v24 likewise traded one family for another without raising the .343 ceiling (`alexandria-kimi-k3-1-20261221-165901`, commit `8cd950a`, .314; `alexandria-kimi-k3-1-20261221-222343`, commit `3a005e6`, .271; `alexandria-kimi-k3-1-20261222-085852`, commit `47ac5dc`, .329).
- **Headroom:** our committed Neon score is .656 over the 14 tasks we could afford and .317 over 29; the largest headroom is the **15 unrun dev tasks** and hard-family feasibility on roof/foundation, not larger prompts. A cheaper run would first fix the register/definition checks and stop before exhaustive optimization; further gains need budget and more independent task validation, not more tokens per pass.
