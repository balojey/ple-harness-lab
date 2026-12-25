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

## D004 — The model roster: the kit is the authority, not the docs — 2026-12-10

- **Commit**: workspace only   **Run**: none
- **Change**: none; a correction of record.
- **Hypothesis**: n/a.
- **Finding**: three sources disagreed on the Google-sponsored models.

  | Source | Count | Contents |
  |---|---|---|
  | Live Kaggle overview (10 Dec) | 11 | Gemini 4 Carbon/Neon/Hydrogen/Argon, 3.8 Flash, 3.1 Pro, Opus 5.5, gpt-oss 120B, GLM 5.2, Gemma 4 26B, Llama 4 Maverick |
  | `google-research/ple` main `5cf736f` (`kit/models.py`, `kit/model_proxy/config.yaml`) | 11 | identical |
  | `submission-template` AGENTS.md (main) | 13 | Argon, 3.8 Flash, 3.1 Pro, Opus 5.5, gpt-oss, **Qwen3 Coder 480B, Qwen3-Next 80B, DeepSeek-V3.2, Kimi K2, MiniMax M2**, GLM 5.2, Gemma 4, Llama 4 |

  `kit validate` accepts the 11 and rejects all five of the extra models named in
  the template's AGENTS.md, e.g. `model_api: google-cloud serves … (not
  'deepseek-v3.2')`.
- **Verdict**: **`uv run python -m kit models` and `kit validate` are the
  authority for the roster.** The template's AGENTS.md is stale in both
  directions (missing the three post-launch Gemini 4 variants, listing five
  models the kit refuses). Consequence for the Bedrock plan: exactly **two**
  exact-weight matches exist (`gpt-oss-120b`, `llama-4-maverick`), not six. The
  five rejected models are unavailable locally *and* unverifiable for the
  evaluator, so no plan may depend on them.

## D005 — Development runs on Amazon Bedrock, submitted runs on google-cloud — 2026-12-10

- **Commit**: `harness` change to `name: alexandria`, `model_api: google-cloud/gpt-oss-120b`
- **Change**: a local LiteLLM proxy (`bedrock/proxy.yaml`) presents the kit's
  model names and serves them from Bedrock. `MODEL_PROXY_URL=http://localhost:4000`
  makes `kit check` and `eval/run.py` treat Bedrock as the model endpoint, so
  `submission.yaml` keeps a `google-cloud/<id>` value throughout.
- **Hypothesis**: Bedrock credits can carry all development, and gpt-oss-120b on
  Bedrock is the *same checkpoint* the evaluator serves, so measurements
  transfer and the Stage 2 reproduction check stays honest.
- **Evidence**:
  - Access probe: GPT-6/6.2, GPT-5.5/5.6, Grok 4.7, GLM 5.4 and Llama 4 are
    denied on this account (form or "provider marked legacy"); the available
    tier is Kimi K3.1, Qwen3-VL-235B, Qwen3-Next-80B, DeepSeek V3.2, MiniMax
    M2.5, Nemotron Super 120B, Devstral 2, gpt-oss 120B.
  - All eight returned correct `tool_calls` via Converse, and three of them
    returned correct `tool_calls` through the proxy's `/v1/chat/completions`.
  - `kit check` after the switch: model, listen, smoke and mcp all PASS.
- **Roster constraint**: only `gpt-oss-120b` is both kit-accepted and served by
  Bedrock with identical weights (D004). Llama 4 would also match but is denied.
- **Local deviation**: snap Docker cannot exec any container started with
  `--security-opt no-new-privileges` (`exec …: operation not permitted`,
  isolated with a flag matrix). `scripts/kit-local-patch.sh` makes `kit/stack.py`
  omit that one flag when `PLE_DROP_NNP=1`, which `./x` sets. The evaluator
  still applies it; no harness behaviour depends on its absence.
- **Verdict**: kept. Cost so far is a few thousand tokens.

## D006 — First measured run: the harness completes, the work is placeholder — 2026-12-10

- **Commit**: `harness` b30d910   **Run**: `alexandria-20261210-162157`   **Tag**: `+first-measured`
- **Change**: enable the run path on this machine. Four environment fixes were
  needed, all snap-Docker hazards (RUNBOOK §0): pre-build task images outside
  the kit's 60-minute cap; move Harbor's build context out of `~/.local`;
  point `TMPDIR` at a visible dir for Harbor's compose files; drop
  `--security-opt no-new-privileges` by default.
- **Hypothesis**: with the pipeline green, the harness would score near the
  template's 0.316/0.000 on these two tasks.
- **Result**: both measured, both **0.000**.
  - `wind-diaphragm-shear`: 0.6 min, 46,994 in / 3,753 out tokens. Produced
    `submission.zip`; its own summary says the nine worksheets were
    "populated with placeholder rows".
  - `foundation-strategy`: 1.0 min, 107,340 in / 7,789 out tokens. Created all
    six files by name and admits "foundation_feasibility_matrix.md (placeholder)".
  - Both labelled `premature_done` in the ledger (2/2 failures, group: process).
- **Verdict**: kept as the local zero point. The finding is not "the model is
  too weak" — it is that the agent never attempted the engineering: it read
  little, computed nothing, wrote placeholders, and declared done. Against a
  6-hour budget it used 0.6–1.0 minutes, so **~99% of the task budget is
  unspent**. That is the headroom, and it is a harness problem before it is a
  model problem.
- **Next experiment**: the same two tasks on `kimi-k3.1` through the same proxy.
  If Kimi also ships placeholders, the harness is the cause; if Kimi does the
  work, capability is. Two tasks, minutes, cents.

## D007 — The Kimi control hung: no watchdog, and one task blocked the set — 2026-12-11

- **Commit**: `harness` b30d910   **Run**: `alexandria-kimi-k3-1-20261210-171348`
- **Change**: the D006 control — same two tasks, `kimi-k3.1` instead of
  gpt-oss-120b, same judge, through the same proxy.
- **Hypothesis**: if Kimi also ships placeholders the harness is at fault; if it
  does the calculations, model capability is.
- **Result**: no score. Kimi made **65 model calls** (gpt-oss made 9) and was
  still working, then `pi` hung:
  - `pi` process state `Ssl`, **0.0% CPU**, `wchan=ep_poll`, **no open sockets**
    for 17 hours. It is not waiting on the model; it is waiting on a tool result
    that never arrived.
  - The proxy stayed healthy throughout (65 × HTTP 200), so the model path is
    not the cause. The stall is in the tool/relay path.
  - Harbor's 6-hour agent limit **did not fire**; the trial ran 17 h.
  - Because `eval/run.py` runs tasks sequentially, `foundation-strategy` never
    started. One stuck tool call blocked the whole set.
- **Verdict**: the control is inconclusive on capability and decisive on
  robustness. Two defects to fix in our harness, in this order:
  1. **A hard deadline that does not depend on events.** `run_process`'s
     `stop_before_sec` check only runs when Pi emits an event, so an agent that
     goes silent is never stopped. A timer must terminate Pi and send `done`
     with the last final message.
  2. **A no-progress watchdog.** If no model call and no tool result arrives for
     N minutes, or a relay request has no reply, the session must end with
     `done` rather than block forever.
  Both matter beyond the dev loop: a hang on one hidden task costs that task and
  burns wall clock, and Stage 2 runs each finalist three times.

## D008 — Correction to D007: the hang was suspend, not the harness — 2026-12-11

- **Commit**: workspace only   **Run**: `alexandria-kimi-k3-1-20261210-171348`
- **Finding**: the machine was suspended overnight. Measured on resume:
  boot time (CLOCK_BOOTTIME, counts suspend) **24.04 h** vs `time.monotonic()`
  (excludes suspend) **7.25 h**, i.e. **16.79 h suspended**, matching `pi`'s
  17.02 h "elapsed". Python's `time.monotonic()` and asyncio's clock do not
  advance during suspend, so Harbor's 6-hour agent limit and every timeout in
  the harness were frozen too.
- **What D007 got wrong**: it attributed the 17 hours to a hung tool call and
  said Harbor's limit "did not fire". Both are explained by suspend. The Kimi
  control is **void** — it must be re-run.
- **What D007 still gets right**: after resume the WebSocket was dead and `pi`
  waited in `ep_poll` with no sockets and 0% CPU, i.e. a lost connection with no
  recovery. A network blip on an evaluation host would produce the same stall,
  so the watchdog remains worthwhile — but it is robustness, not the explanation
  for this run, and it is no longer the top priority.
- **Mitigation**: `scripts/run-dev*.sh` now wrap the run in
  `systemd-inhibit --what=sleep:idle --mode=block`, so a long run cannot be
  suspended mid-flight. Suspend is still possible manually; check
  `python3 -c "print(open('/proc/uptime').read())"` against `time.monotonic()`
  before trusting any wall-clock anomaly in a run.

## D009 — Kimi control result: 0.222 mean, and the failure is feasibility, not effort — 2026-12-11

- **Commit**: `harness` b30d910   **Run**: `alexandria-kimi-k3-1-20261211-102748`
  **Tag**: `+control-kimi`
- **Change**: same harness, same judge (`kimi-k3.1`), same two tasks as D006;
  only the model changed (gpt-oss-120b → kimi-k3.1).
- **Hypothesis**: if Kimi also ships placeholders, the harness is at fault.
- **Result**: mean **0.222** over 2 tasks, complete.
  - `wind-diaphragm-shear` **0.1762** (59.6 min, 12.8M in / 97k out)
  - `foundation-strategy` **0.2687** (56.2 min, 12.5M in / 96k out)
  - gpt-oss-120b on the same two tasks: 0.0000 / 0.0000.
  - Artifacts corroborate it: Kimi's `submission.zip` is 151 KB (a 774 KB DXF, a
    65 KB calculations PDF, a 4.9 KB design basis); gpt-oss's is 32 KB with a
    469-byte design basis.
- **Why 0.176 and not more** (from the verifier, not inferred):
  `grader_reward 0.0779`; the paper rule is `0.4 p + 0.6 [h=1] O'` and
  **`feasible_all_scenarios: False`**, so the 60% objective component paid
  **0.0000** despite `objective_raw 0.694`. Hard-constraint mean 0.578, min 0.545
  over 7 items; register recall_hard 0.727, precision 0.914, 3 wrong rows.
  The agent's final message claimed "local audits passed for structural checks,
  load equilibrium" — it checked feasibility in *a* scenario, not all of them.
- **Verdict**: capability is confirmed as the dominant variable at this stage, and
  the failure is now specific and fixable: **verify feasibility across every
  scenario before optimising cost, and before sending `done`.** Labelled
  `premature_done` (claimed a check it had not performed).
- **Caveats**: two tasks, not 29; `foundation-strategy` is judge-graded and the
  judge was the same model being graded, so 0.269 is an upper bound; the dev-set
  revision (9ca4de83) differs from the one behind the template's 0.491.

## D010 — Harness v1: read first, no placeholders, verify every scenario — 2026-12-11

- **Commit**: `harness` (this commit)   **Run**: pending   **Tag**: `+harness-v1`
- **Change**: one prompt, six steps, appended to Pi's system prompt: inventory and
  read the workspace before acting; state the exact deliverable paths and
  constraints; compute with code, never by eye; never leave placeholder or example
  values; verify that every deliverable exists, is complete, unit-consistent and
  feasible in **every** scenario before finishing; only then summarise. Plus an
  explicit "you have a large time budget, do not stop early".
- **Hypothesis**: `wind-diaphragm-shear` rises above 0.176 (the failed item is a
  hard-constraint feasibility check that a real re-check would catch), and
  `foundation-strategy` above 0.269. gpt-oss-120b should move most, from 0.000,
  because its failure was the absence of any attempt.
- **Tasks**: the same two, same model (`kimi-k3.1`), same judge (`kimi-k3.1`), so
  the only changed variable is the prompt.
- **Result**: pending.
- **Verdict**: open. If the delta is zero, the prompt is not the lever and the
  next change is a mechanical guard: refuse `done` on deliverables that look like
  placeholders, and re-prompt when an agent finishes in a small fraction of the
  budget.

## D011 — Both prompt rewrites lost; the template's prompt is the better harness — 2026-12-14

- **Runs**: `alexandria-kimi-k3-1-20261211-102748` (v0, 0.222),
  `…-20261211-163749` (v1, killed at 87 min with no deliverable),
  `…-20261214-095331` (v2, 0.065).
- **Change**: two successive rewrites of the prompt Pi receives.
  - **v1**: six mandatory steps — inventory and read first, state deliverable
    paths, compute with code, never leave placeholders, verify feasibility in
    every scenario, then summarise; "you have a large time budget, do not stop
    early".
  - **v2**: v1 plus "write a complete first version as soon as you have the
    numbers, then refine it in place".
- **Result** (same model `kimi-k3.1`, same judge, same two tasks):

  | prompt | wind | foundation | mean | foundation duration |
  |---|---|---|---|---|
  | template (v0) | **0.176** | **0.269** | **0.222** | 56.2 min |
  | v1 | — | — | killed | (nothing written at 87 min) |
  | v2 | 0.130 | 0.000 | 0.065 | 14.6 min |

- **Verdict**: reverted both, restoring the template's prompt verbatim
  (`54b8d4d`). Two mechanisms, both plausible:
  1. A six-step checklist displaces computation. v1 spent its budget reading and
     checking and never produced a file.
  2. "Write a complete first version early" licenses stopping. v2 cut
     `foundation-strategy` from 56.2 to 14.6 minutes and from 0.269 to 0.000 — the
     agent treated its first version as the deliverable.
- **Keep**: vendoring `node_modules` (build 62 min → **90 s**), which is unrelated
  to behaviour and unlocks iteration speed.
- **Lesson for the writeup**: the prompt is a load-bearing part of the harness and
  longer is not better. Every future prompt change is one clause at a time, on 8
  tasks, against the template as the control.

## D012 — Scope locked to the 8-task baseline until the harness and writeup win — 2026-12-15

- **Change**: no work on the other 21 dev tasks, no full-set runs, no new task
  images, no runs outside the 8, until the harness and writeup are submission-grade.
- **The 8** (2 per discipline; 4 `checks`, 2 `checks-judge`, 2 `rubric`):
  `wind-diaphragm-shear`, `roof-deck-design` (structural);
  `foundation-strategy`, `data-center-site-model` (civil);
  `lv-cable-sizing`, `solar-supplemental-review` (electrical);
  `heat-rejection-life-cycle-cost`, `les-mesh-resolution` (mechanical).
- **Why**: image builds cost ~1 h each on this network, so 29 tasks is a 29-hour
  tax that buys no information the 8 cannot give. The 8 cover every discipline
  and every grading mode.
- **What the final submission still needs (plan for, do not do now)**:
  1. `artifacts/` for all 29 dev tasks in the submitted commit — missing folders
     count 0, so a full 29-task run on the declared model happens once, after the
     harness is frozen, with all 21 remaining images prebuilt overnight.
  2. Rubric criterion 3 asks for the 29 dev tasks on ≥2 models; with 8 tasks we
     report honestly and, if time allows, run the 29×2 sweep after the harness is
     frozen (images already built by then).
- **Ablation protocol on the 8**: one clause or one structural change at a time
  against the template prompt as control; anything that touches `harness/` waits
  until the in-flight run finishes, because the runner re-copies the entry per
  task and an edit would contaminate the remaining tasks.

## D013 — Flagship protocol: iterate on one task, validate on the other seven — 2026-12-15

- **Rule**: once the 8-task baseline is complete, pick **one flagship task** from
  the 8. Every substantial harness change runs **only** on the flagship. After up
  to **3** substantial improvements that helped there, run the current harness on
  the **other 7** to check the gains generalise. Repeat the cycle.
- **Why**: an 8-task run is ~8 h of wall-clock and ~100 M tokens; a single task is
  ~40–60 min. A funnel lets us try more ideas per day without pretending one task
  is the dev set.
- **Guardrails** (the parts that make it safe rather than wishful):
  1. **Flagship = a `checks` task with headroom and a detailed verifier.** A
     deterministic grader makes small deltas legible (a rubric task's judge noise
     would swamp them). Preference: `wind-diaphragm-shear` — 0.154, 37 min, and
     its verifier names the failing constraint families.
  2. **One change at a time, even on the flagship.** Three accumulated changes
     whose effects cannot be separated are three uncontrolled experiments.
  3. **`foundation-strategy` (judge-graded) and the rubric tasks stay as the
     honesty check.** A gain that shows on the flagship but not on the other 7
     means we tuned to the flagship, not the harness — record it as such.
  4. **Record the flagship decision and every cycle** (which changes, flagship
     score, 8-task scores) so the writeup's ablation table writes itself.

## D014 — 8-task baseline (template prompt, kimi-k3.1, rev cff3e546): mean 0.2102 — 2026-12-16

- **Runs**: `alexandria-kimi-k3-1-20261215-123714` (wind) + seven
  `…-20261215-15*`/`16*` runs on EC2. 8/8 measured.
- **Conditions**: template prompt, `kimi-k3.1` (via Bedrock proxy), judge
  `kimi-k3.1`, dataset `cff3e546812e`, 41–68 min/task, 64.8M input / 0.71M
  output tokens total.

  | task | grading | score | min |
  |---|---|---|---|
  | lv-cable-sizing | checks-judge | **0.771** | 34.8 |
  | les-mesh-resolution | rubric | 0.317 | 4.0 |
  | solar-supplemental-review | rubric | 0.247 | 9.5 |
  | roof-deck-design | checks | 0.193 | 67.9 |
  | wind-diaphragm-shear | checks | 0.154 | 36.7 |
  | data-center-site-model | checks | 0.000 | 5.3 |
  | foundation-strategy | checks-judge | 0.000 | 16.7 |
  | heat-rejection-life-cycle-cost | checks | 0.000 | 24.1 |
  | **mean** | | **0.2102** | |

- **Failures**:
  - `foundation-strategy`: agent stopped mid-work at 16.7 min; verifier
    `ERR_NO_SUBMISSION` — no `submission.zip` → `premature_done`.
  - `heat-rejection-life-cycle-cost`: stopped mid-thought at 24.1 min, no files
    collected → `premature_done`.
  - `data-center-site-model`: model.ifc delivered but verifier
    `GEOMETRY_INVALID` ("DH_P1 overlaps SUB") — the only structural failure of
    the three zeros; not yet labelled (needs diagnosis).
- **Comparison** (same tasks, template's committed Opus 5.5 artifacts, older
  revision, Opus judge): 0.316 / 0.286 / 0.000 / 1.000 / 0.907 / 0.208 / 0.692 /
  0.537, mean 0.491 — Kimi + template prompt is 0.21 vs Opus's 0.49, as expected.
- **Verdict**: this is the baseline every ablation is measured against.

## D015 — Flagship selected: `wind-diaphragm-shear` — 2026-12-16

- **Choice**: `wind-diaphragm-shear` — `checks` task (deterministic), 37 min,
  0.154, with a verifier that names every failing constraint family
  (`feasible_all_scenarios: False`, `O_raw 0.774 → paid 0.000`).
- **Why not the highest score**: `lv-cable-sizing` (0.771) has little headroom;
  rubric tasks carry judge noise. The flagship is where a harness change has
  room to show.
- **Rule (D013)**: substantial changes run on the flagship only; after up to 3
  that help, validate on the other 7.

## D016 — Ablation 1 on the flagship: every constraint family, every load case — 2026-12-16

- **Commit**: `harness` 275a631   **Run**: pending (`flagship-v3.log` on EC2)
  **Tag**: `+v3-all-families`
- **Change**: one sentence added to the template prompt (everything else
  identical):
  > "Before you finish, list every constraint family named in the criteria
  > documents and check the design against each one in every load case; do not
  > report all checks passed for a family you did not check."
- **Hypothesis**: `wind-diaphragm-shear` rises above **0.154**. Specifically:
  `feasible_all_scenarios` flips to True for the families the agent previously
  ignored (G3_PIERS, G11_EMBED_SPACING, G14_SCHEDULE, F9–F12 agreement, D1), or
  at least `register.recall_hard` rises above 0.727 and `mean_p` above 0.385.
- **Falsification**: score ≤ 0.154 with the same failing families → the prompt
  is not the lever; the next candidate is structural (a second verification
  pass after the deliverable exists).
- **Cost**: one flagship run, ~40–60 min, ~7–25M input tokens.
- **Result**: pending.

## D017 — Ablation 1 result: the "every constraint family" clause made it worse — 2026-12-16

- **Run**: `alexandria-kimi-k3-1-20261215-235911` on `wind-diaphragm-shear`.
- **Result**: **0.094** vs 0.154 baseline. Falsified.
  - `mean_p` 0.385 → 0.234; `objective_raw` 0.774 → 0.594;
    `feasible_all_scenarios` still False; `recall_hard` 0.727 → 0.485;
    `precision` 0.878 → 0.767; register rows 41 → 30, wrong 5 → 7.
  - `G3_PIERS`, `G11_EMBED_SPACING`, `G14_SCHEDULE` still fail 7/7 scenarios.
- **Reverted** (`0e5d7c3`). Prompts are not the lever: two prompt rewrites have
  now both lost to the template prompt.
- **What the criteria actually say** (read from the dev task's grader):
  each family names a **governing source**, and the failing families cite the
  as-built 2026 Federated IFC model and the connection vendor data — not the
  drawings or the superseded archive. The agent read the IFC but did not test
  the delivered schedule against it.

## D018 — Ablation 2: an independent audit pass against each criterion's source — 2026-12-16

- **Commit**: `harness` 1277ee1   **Run**: pending (`flagship-v4.log` on EC2)
  **Tag**: `+v4-audit-pass`
- **Change** (structural, not a prompt clause): after Pi's first session ends,
  if time remains (> 20 min), a **fresh Pi session** audits the deliverables:
  list every constraint family + its governing source, check the delivered files
  against each in every load case, fix violations in place, re-check.
  The first pass's prompt is back to the template verbatim.
- **Hypothesis**: `wind-diaphragm-shear` > **0.154**; families that failed 7/7
  because the wrong source was used (G3_PIERS, G11_EMBED_SPACING, G14_SCHEDULE)
  flip to passing or at least `recall_hard` > 0.727 with `mean_p` > 0.385.
- **Falsification**: ≤ 0.154 with the same families failing → a second pass of
  the same model does not catch it either; next move is a task-agnostic tool
  (IFC/schedule cross-check) or accept the ceiling and pivot to the writeup.
- **Cost**: first pass + audit pass (~1.5× one run).

## D019 — Ablation 2 result: the audit pass worked — 0.154 → 0.257 — 2026-12-16

- **Run**: `alexandria-kimi-k3-1-20261216-004813` on `wind-diaphragm-shear`
  (v4 = template prompt + independent audit pass).
- **Result**: **0.2571** vs 0.154 baseline, **+0.103** (+67%). 43.8 min
  (baseline 36.7), 14.1M in / 138k out. The audit pass ran (59 "audit" mentions
  in the transcript; the agent wrote `work/audit.py`).
- **Verifier**:
  - `mean_p` **0.385 → 0.643** (+0.258) and `grader_reward` 0.060 → 0.165.
  - **`G3_PIERS`, `G11_EMBED_SPACING`, `G14_SCHEDULE` no longer fail** — the
    three families that were stuck at 7/7 in baseline and v3 are gone.
  - Register: precision 0.878 → 0.976, wrong rows 5 → 1, recall_hard 0.727
    (unchanged; rows filed 41).
  - Still failing: `F9_SHEAR_AGREE` (7/7), `F10_REACT_AGREE` (7/7),
    `F12_CHORD_AGREE` (4/7), `F4_PIER_BASE` (2/7). `feasible_all_scenarios`
    still False → the 60% objective component still pays 0 (O_raw 0.586).
- **Verdict**: **kept.** First change to beat the template prompt. The remaining
  failures are the *_AGREE_* family — cross-deliverable consistency checks — and
  feasibility, which is the next target.

## D020 — Ablation 3: audit re-derives the analysis and reconciles reported numbers — 2026-12-16

- **Commit**: `harness` 95e46bb   **Run**: pending (`flagship-v5.log` on EC2)
  **Tag**: `+v5-reanalysis`
- **Change**: one added step in the audit pass (VERIFY prompt): after checking
  every constraint family against its governing source, **re-derive the
  governing analysis independently** from the criteria (fresh script), compare
  every reported number (station unit shears, wall-line reactions and line
  loads, chord/collector forces, deflections) against it, fix discrepancies.
  First pass and everything else identical to v4.
- **Hypothesis**: `wind-diaphragm-shear` > **0.257**; the failing
  `F9_SHEAR_AGREE` (7/7), `F10_REACT_AGREE` (7/7), `F12_CHORD_AGREE` (4/7)
  reduce or clear, `mean_p` > 0.643.
- **Falsification**: ≤ 0.257 with the same agreement failures → the re-analysis
  disagreement is a modelling assumption we cannot reach from the harness, and
  the next move is to validate v4 on the other 7 tasks.
- **Cost**: ~1 flagship run (v4 took 44 min, 14.1M in).

## D021 — Ablation 3 result: re-derivation step hurt (0.198 vs 0.257); back to v4, validate on the other 7 — 2026-12-16

- **Run**: `alexandria-kimi-k3-1-20261216-014343` on `wind-diaphragm-shear`
  (v5 = v4 audit pass + "re-derive the analysis independently and reconcile
  every reported number").
- **Result**: **0.1984** vs v4 **0.2571**, 100.5 min (v4 43.8), 16.4M in / 127k out.
  Falsified per D020.
  - `mean_p` 0.643 → 0.496; register precision 0.976 → 0.927, wrong rows 1 → 3;
    `recall_hard` 0.727 → 0.788.
  - **G3_PIERS and G11_EMBED_SPACING are back at 7/7** (v4 had fixed them);
    `F9_SHEAR_AGREE` / `F10_REACT_AGREE` still 7/7. `feasible_all` False.
- **Verdict**: reverted to v4 (`2ccfadf`). Two changes tried after the baseline:
  v3 (clause, worse) and v5 (re-derive step, worse); v4 (audit pass) is the one
  keeper. Per D013, **validate v4 on the other 7 tasks** now (state file reset;
  2 parallel runners on EC2).

## D022 — v4 validation on the other 7: mean 0.205 → 0.382 (7 tasks); solar pending — 2026-12-16

- **Runs**: `alexandria-kimi-k3-1-20261216-090630` … `-122143` (2 parallel runners
  on EC2, isolated entry dirs), template prompt + v4 audit pass.
- **Result** (7 of 8 measured; solar re-running after EC2 ran out of disk):

  | task | baseline | v4 | Δ |
  |---|---|---|---|
  | data-center-site-model | 0.000 | **1.000** | +1.000 |
  | wind-diaphragm-shear | 0.154 | **0.257** | +0.103 |
  | roof-deck-design | 0.193 | **0.267** | +0.074 |
  | heat-rejection-life-cycle-cost | 0.000 | 0.057 | +0.057 |
  | les-mesh-resolution | 0.317 | 0.329 | +0.012 |
  | lv-cable-sizing | 0.771 | 0.763 | −0.008 |
  | foundation-strategy | 0.000 | 0.000 | 0 |
  | solar-supplemental-review | 0.247 | pending (disk-full, re-run) | |
  | **7-task mean** | **0.205** | **0.382** | **+0.177** |

- **Notes**: `data-center-site-model` went from `GEOMETRY_INVALID` to a perfect
  1.000; `foundation-strategy` still ended with `ERR_NO_SUBMISSION` after 76 min
  (the audit did not save it); `lv-cable-sizing` unchanged at 3.7× the time.
  EC2 root disk filled mid-solar (build cache 30 GB); pruned, re-running.
- **Verdict**: v4 generalises. 1 of 2 changes after the baseline helped; validate
  result recorded, next change or freeze once solar lands.

## D023 — v4 validation complete: 8-task mean 0.2102 → 0.3699 — 2026-12-16

- **Run**: `alexandria-kimi-k3-1-20261216-135331` (solar, 0.2857) completes the
  v4 validation; all 8 measured on the template prompt + audit pass.
- **Result**:

  | task | baseline | v4 | Δ |
  |---|---|---|---|
  | data-center-site-model | 0.000 | **1.000** | +1.000 |
  | roof-deck-design | 0.193 | 0.267 | +0.074 |
  | solar-supplemental-review | 0.247 | 0.286 | +0.039 |
  | wind-diaphragm-shear | 0.154 | 0.257 | +0.103 |
  | heat-rejection-life-cycle-cost | 0.000 | 0.057 | +0.057 |
  | les-mesh-resolution | 0.317 | 0.329 | +0.012 |
  | lv-cable-sizing | 0.771 | 0.763 | −0.008 |
  | foundation-strategy | 0.000 | 0.000 | 0 |
  | **mean** | **0.2102** | **0.3699** | **+0.160** |

- **Verdict**: v4 kept. One of two changes after the baseline helped; validation
  confirms it generalises (6 of 8 up, 1 flat, 1 down by noise).
- **Ops**: EC2 root volume expanded 120 → 320 GB (the 32 GB solar image and
  9–32 GB build caches had been filling a 116 GB disk); les-mesh image rebuilt
  after disk emergency; prebuild script fixed for the EC2 cache path.

## D024 — Ablation 4 (v6): use the model's real context/output limits — 2026-12-16

- **Commit**: `harness` a766ba1   **Run**: pending (`flagship-v6.log` on EC2)
  **Tag**: `+v6-real-limits`
- **Change**: `UNKNOWN_MODEL` hardcoded `contextWindow 128000 / maxTokens 16384`;
  the proxy reports Kimi K3.1 at **868,928 input / 131,072 output**. Pi was
  compacting a 7× larger model at 128k (56 compactions in `foundation-strategy`),
  then sending `max_output_tokens: 1` → Bedrock 400 → 600 requests → no
  submission. `limits_for()` now reads the model's limits from the endpoint's
  `/v1/models`, falling back to `UNKNOWN_MODEL` when the endpoint does not
  answer.
- **Hypothesis**: tasks that hit compaction loops stop dying — `foundation-strategy`
  (0.000 at baseline and v4) rises off zero; flagship `wind-diaphragm-shear`
  ≥ 0.257 (fewer compactions, fewer 400s).
- **Falsification**: flagship < 0.257 with no change in compaction count.
- **Test**: flagship first (D013).

## D025 — v6 on the flagship: 0.208 vs v4 0.257; compactions 56→0, but score down — 2026-12-16

- **Run**: `alexandria-kimi-k3-1-20261216-152238` (wind, v6 = v4 + real limits).
- **Result**: **0.2079** vs v4 0.2571 (−0.049), 24.1 min (v4 43.8), 23.2M in.
  - Mechanism worked: transcript has **0 compactions and 0 `max_output_tokens` 400s**.
  - `mean_p` 0.643 → 0.520; precision 0.976 → 0.78; wrong rows 1 → 11;
    `G3_PIERS` back 7/7.
  - Plausible cause: with the window 7× larger, context grows to ~800k tokens
    per call and quality drops, outweighing the compaction savings on this task.
- **Decision**: the D024 falsification was "< 0.257 with no change in
  compaction count"; the count did change, so the mechanism is not disproven —
  only the trade is negative on wind. Test v6 on its real target
  (`foundation-strategy`, where v4 died in a 56-compaction loop) before deciding:
  v6 beats v4 on the 8-task mean iff foundation scores > 0.049.

## D026 — Correction: v6 used LiteLLM's derived limits, not AWS's; v7 uses 1,000,000 / 524,288 — 2026-12-16

- **What was wrong in v6**: `limits_for()` trusted the proxy's `/v1/models`, which
  reports `max_input_tokens 868,928 / max_output_tokens 131,072`. 868,928 is
  exactly 1,000,000 − 131,072 — LiteLLM's derived input budget, not the model's
  context window. I also imposed my own `min(out, 32768)` cap, from nowhere.
- **AWS's numbers**: 1-million-token context window (AWS what's-new); Bedrock
  accepts `max_tokens` 524,288 (HTTP 200) and rejects 1,048,576 (HTTP 400,
  "The task request was rejected by the target"). So context ≈ 1,000,000 and
  max output = 524,288.
- **Change (v7, `harness` be0e89d)**: explicit `KNOWN_LIMITS = {"kimi-k3.1":
  {contextWindow: 1000000, maxTokens: 524288}}` checked before `/v1/models`;
  for models only the endpoint knows, contextWindow = input + output; no 32k cap.
- **Test**: v6 foundation-strategy (in flight) still answers "does raising limits
  off 128k rescue foundation"; v7 flagship (`+v7-aws-limits`) runs alongside.

## D027 — Incident: mis-sourced model limits invalidated the v6/v7 runs — 2026-12-16

- **What happened**: v6 set Pi's limits from the proxy's `/v1/models` (868,928
  input / 131,072 output = LiteLLM's derived input budget) and applied an
  invented `min(out, 32768)` cap. The real AWS limits are 1,000,000 context and
  524,288 output.
- **Cost**: the v6 flagship run (23.2M in / 0.14M out) is invalid as an
  experiment; two runs in flight (v6 foundation, v7 flagship) were killed.
- **Actions**: all tasks stopped (EC2 evals 0, containers 0, local idle); the
  v6 run removed from `evidence/data/{runs,tasks}.csv` and its raw directory
  moved to `ple/runs-invalid/`; `harness.py` reverted to the validated v4
  (`fe3dd23`, audit pass only, template limits restored).
- **Rules added**: (1) take model limits from the provider's own documentation
  or a direct API probe, never from a proxy's derived fields; (2) never invent a
  cap — if a parameter is unclear, test it against the service; (3) run a
  configuration change on a single flagship and verify its record before
  launching anything else.

## D028 — v7 limits re-applied on v4; flagship + foundation-strategy run in parallel — 2026-12-16

- **Commit**: `harness` 7b8d983 (v4 audit pass + `KNOWN_LIMITS`: kimi-k3.1
  contextWindow 1,000,000, maxTokens 524,288 per AWS, verified by probe).
- **Runs**: two parallel evals on EC2, separate dev-entry dirs:
  `PLE_BENCH_DIR=~/ple-bench-v7a` for `wind-diaphragm-shear` (flagship) and
  `~/ple-bench-v7b` for `foundation-strategy`.
- **Hypotheses**: flagship ≥ 0.257 (v4) — the 32k cap may have truncated replies
  in the invalid v6 run; `foundation-strategy` > 0.000 — it died in a
  56-compaction loop under 128k limits.
- **Falsification**: flagship < 0.257 with the correct limits → limits are not a
  lever and v4 is frozen.

## D029 — v7 result: correct limits rescue foundation-strategy (0.000 → 0.353) but flagship drops (0.257 → 0.186) — 2026-12-16

- **Runs** (harness `7b8d983` = v4 audit pass + `KNOWN_LIMITS` kimi-k3.1
  1,000,000 / 524,288, tag `+v7-aws-limits`):
  - **flagship `wind-diaphragm-shear`**: `alexandria-kimi-k3-1-20261216-162000`
    → **0.1857** vs v4 0.2571 (D019), 40.4 min, 20.7M in / 105k out.
    `feasible_all_scenarios` still False (`objective_paid` 0), `mean_p` 0.464
    (v4 0.643), register precision 0.927, wrong rows 3, `recall_hard` 0.758.
    Same blocking families 7/7: `G3_PIERS`, `F9_SHEAR_AGREE`, `F10_REACT_AGREE`,
    `F12_CHORD_AGREE`, `D1_GOVERNING`; plus `F4_PIER_BASE` 5/7 and
    `F5_EMBED_CAPACITY` 5/7.
  - **`foundation-strategy`**: `alexandria-kimi-k3-1-20261216-162000-2`
    → **0.353125** vs v4 0.000, 96.0 min, 101.3M in (100.4M cache) / 170k out.
    `exec_status ok`, `valid 1.0`, judge ok. Verifier: `mean_p` 0.883,
    register recall/precision 1.0 (59 rows), 3 of 4 pads improved, 2 rigs
    required; `full_compliance_rate` 0.0 so `objective_prime` 0.0 and the 60%
    objective component still pays 0; remaining per-pad failures F12, F14, F24,
    J2 (hard pass 0.25).
- **Interpretation**: the wrong 128k window caused the 56-compaction loop and
  the `max_output_tokens: 1` 400s that killed foundation under v4; with the AWS
  limits it produces a complete, valid, judge-scored submission. On the
  flagship the corrected limits are **not** a lever — the same agreement/pier
  families fail; the 0.186 vs 0.257 difference is within the task's observed
  run-to-run spread (wind has scored 0.094–0.257 across prompt variants) but is
  recorded as a drop per the D028 falsification rule.
- **Decision**: **keep v7** — it fixes a hard failure mode (foundation 0 → 0.353)
  at the cost of a flagship run that fails for the same reasons as before.
  8-task mean estimate: 0.3699 + (0.3531 − 0.000)/8 − (0.2571 − 0.1857)/8
  ≈ **0.381**. Harness left at `47135b2` (v7 + Gemini 4 limits + Claude guard).
- **Ops note**: `foundation-strategy` `trial.log` shows one best-effort artifact
  copy failure (`/filesystem/filesystem/.../submission.zip`) but `capture.json`
  captured the deliverable and the verifier scored it (0.353125); the grading
  result is valid.

## D030 — Diagnosis of v7 flagship drop: criterion-conformance bugs in the agent's DIAPH-MT, not the context limits — 2026-12-16

- **Question**: why did the flagship fall 0.257 (v4) → 0.186 (v7) when the only
  change was the corrected context/output limits? Answer: it did not cause it.
  Both runs have the same class of failure (reported quantities disagree with
  the EOR re-analysis), and v7 additionally failed 3 hard families that v4
  happened to pass.
- **Proof of the v7 failure mechanism** (reproduced `/tmp/opencode/verify_rootcause.py`
  against the frozen grader on the v7 submission):
  - Replacing the grader's modeled line loads with (a) a **uniform average over
    each wall line** instead of the piecewise per-patch loads of EOR §6.4/§9.5 and
    (b) **flipped load direction on the two generator-yard lines N2 and E2**
    reproduces every reported v7 quantity across all 12 scenarios:
    max |diff| = 0.011 kip reactions, 0.99 plf stations, 0.12 kip chords,
    0.0011 in drift (i.e. only rounding).
- **What the agent missed in the criteria**:
  1. **§6.4 / §9.5**: roof-level line load is piecewise per panel/patch (Cp
     varies along each line; N1 has the 36-ft screen wall over N108–N111 with a
     bigger parapet lever). v7 averaged the total line load uniformly over the
     whole line, changing the shear distribution (F9/F10/F12/F13 agreement).
  2. **§6.5**: line load acts along each wall's inward normal. The agent's LINES
     table set inward normals for S/E/N1/W but **outward** for N2 and E2
     (re-entrant generator-yard boundary), reversing those loads and
     redistributing reactions away from E2/N2 → E201 under-designed for base
     connection/embeds (F4/F5) and N202 unreinforced for overturning (F6).
  3. **§5.4**: the 1.5-ft S14-P2 leg is to be neglected; v7 included it as a
     `Piers` row with k=0 → extra unmatched row failed hard `G3_PIERS` in all
     7 scenarios (v4 had 73 rows and passed).
  4. The design (deck zones/chords/embeds/ties) was optimized against the wrong
     load model, so hard checks failed under the EOR re-analysis; the v7
     governing table also named W07 for line E where the correct re-analysis
     has a near tie W10/W01/W05 (D1 soft fail).
- **Why v4 scored higher**: v4 also failed F9/F10/F12 (same agreement class)
  and F4 in 2 scenarios, but passed G3, F5, F6, F13 and D1. v7's extra hard
  failures lower p from 0.643 to 0.464 (score 0.4·p + 0.6·[h=1]·O′ = 0.257 vs
  0.186). The larger window only removed compactions (v4 had 8 compaction
  events, v7 none); it did not make the analysis conform to the criteria.
- **Harness change v8**: strengthen the fresh audit pass (VERIFY) with a
  criteria-conformance protocol: map every analysis/load rule to code; derive
  load/support signs from geometry including every re-entrant boundary; apply
  the specified distribution rather than an average; omit neglected items from
  schedules; regenerate all tables and hard-constraint checks from the final
  model before cost optimization; test features the published verification
  example does not exercise.
- **Hypothesis for v8**: flagship > 0.257 — at minimum `G3_PIERS`, `F4/F5/F6`,
  `F9/F10/F12`, `F13`, `D1` stop failing together; `feasible_all_scenarios`
  may still be false only if the remaining model difference is genuinely
  uncatchable.
- **Falsification**: v8 ≤ 0.257 with the same load-distribution/normal/narrow-leg
  errors ⇒ prompt-only audit is not enough; next move is structural (e.g.
  cross-model audit pass or a harness-enforced conformance-test step).

## D031 — v8 conformance-audit result: worse (0.149 vs v7 0.186, v4 0.257) — 2026-12-17

- **Run**: `alexandria-kimi-k3-1-20261216-182955` on `wind-diaphragm-shear`
  (harness `e67d508`, tag `+v8-conformance-audit`), 83.5 min, 27.6M in / 121k out,
  installed cost 190,480.15.
- **Result**: **0.1492** — mean_p 0.373 (v7 0.464, v4 0.643). Falsified per
  D030. `feasible_all_scenarios` still False. Failing families per scenario:
  `G3_PIERS`, `G11_EMBED_SPACING`, `G14_SCHEDULE`, `F4_PIER_BASE`,
  `F5_EMBED_CAPACITY`, `F6_OVERTURNING`, `F7_DIAPH_DRIFT`, `F9_SHEAR_AGREE`,
  `F10_REACT_AGREE`, `F12_CHORD_AGREE` (7–10 families vs v7's 6–9).
- **What the audit pass actually did** (negative result, not noise):
  - It did **fix two things**: E2 load direction and omission of the 1.5-ft
    S14 leg (Piers now 73 rows, matching 73 reference piers; E201/E2 direction
    now tracks the reference better).
  - It **introduced schedule regressions** while regenerating deliverables:
    * `Piers.k_kip_per_in` is **12× too large** (6691.7 vs 557.6 kip/in — wrote
      the model's kip/ft spring constant into the kip/in column) → `G3_PIERS`;
    * `Diaphragm` sheet is **all zeros** for every scenario/station → `F9`;
    * embed counts cut to the spacing minimum without the minimum-count rule
      (2 for a 12-ft panel vs 3 required) → `G11_EMBED_SPACING` and `F5`;
    * a `TOTAL INSTALLED COST` row was added to the Cost sheet, so the grader
      (which sums item rows) saw double the cost (380,960 vs 190,480) →
      `G14_SCHEDULE`;
    * the cheaper deck layout made drift 0.553 > 0.55 (`F7`) and left N204,
      N110, N111 overturning (`F6`), E201 base 17.5 > 14.0 (`F4`).
  - Load modeling improved only partially: `F10` now fails only N2/N1 (reported
    10.3 vs 15.6, 13.1 vs 21.7 in W02), while E/E2/S/W agree; the line-load
    averaging / remaining normal issue persists.
- **Why it regressed**: the v8 prompt told the audit session to "regenerate all
  reported schedules ... from the final model", triggering a broad rewrite of
  the submission generator in the audit session (28 min) without re-verifying
  the new generator's units, empty columns, minimum counts and Cost-sheet
  format. Prompt-only audit pressure caused tool/unit regressions.
- **Verdict**: **revert VERIFY to the v4 prompt** (keep the v7 limits), i.e.
  harness back to `47135b2` state for prompts; `+v8-conformance-audit` kept in
  ledger as a negative result. Next structural step per D030: cross-model
  audit pass (fresh session with a different capable model) or
  harness-enforced generator checks, not more prompt text.

## D032 — Mean check and freeze decision — 2026-12-17

- **Arithmetic correction to D029**: replacing v4's two measured tasks with
  v7's results gives 0.3699 + (0.3531 − 0.000)/8 + (0.1857 − 0.2571)/8 =
  **0.4051**, not 0.381. The full-dev mean has not fallen: the only complete
  8-task measurement is v4 = **0.3699**; v7's two measured tasks project
  **≈0.405**; v8 was a single-task experiment (0.149) and is reverted.
- **Freeze**: harness `a2365f1` (validated v4 prompt + corrected 1M/524k Kimi
  limits + Gemini/Claude guards). No further prompt-only audit changes without
  a full-dev measurement. Single-task flagship variance (0.094–0.257 across
  prompt variants) is not the mean.
- **Priority shift**: finish required qualification/Stage-2 evidence (GCP
  google-cloud model access, locked 8-task validation, cross-model sweep,
  efficiency sweep, prices/figures, writeup) before attempting more harness
  changes; structural changes only (e.g. cross-model audit) if time remains.

## D033 — Budget-constrained plan: DeepSeek V3.2 dev baseline, GCP reserved for frozen final gate — 2026-12-17

- **Constraint**: GCP trial credits (~$300) are a final-gate budget only; AWS budget
  is ~$2000 total (~$400 already spent, mostly Kimi K3.1 exploration). Kimi is
  retired as the exploration model; gpt-oss is not used as a capability model.
- **Locked config**: harness `a2365f1` (v4 audit prompt + corrected Kimi limits
  + Gemini/Claude guards). No harness edits during the baseline.
- **Main dev model**: DeepSeek V3.2 on Bedrock ($0.62/$1.85 per 1M tokens vs
  Kimi list $4/$22). Qwen3-Next-80B ($0.14/$1.20) is available for cheap smoke
  screens later. Kimi only for a final confirmation of a candidate change.
- **Action now**: run the locked harness on all 8 dev tasks with DeepSeek V3.2
  (two parallel runners on EC2, isolated entry dirs) to establish a second
  model column and a cheap iteration baseline. Writeup deferred per user;
  GCP remains locked until harness is frozen.
- **Hypothesis**: DeepSeek baseline is measurable/parseable across the 8 tasks
  (no image or Harness-level failures), giving a reference for screening
  structural changes and cross-model evidence at low cost.

## D034 — Nova 2 Lite as dev proxy (model access verified; reasoning enabled) — 2026-12-17

- **Why**: DeepSeek V3.2 baseline finished 8/8 at very low scores (mean
  ~0.02; wind 0.011 mean_p 0.028; lv 0.091; roof 0.000 parse error; foundation
  0.000 no submission; heat 0.000 DSML tool-call leak; solar 0.013; les 0.024;
  data-center 0.000) — capability and tool-call format failures, not a harness
  regression (same harness `a2365f1` scored 0.3699 on Kimi v4). It is retired
  as a capability proxy.
- **Nova 2 Lite verified available**: `aws bedrock list-foundation-models` /
  `list-inference-profiles` show `amazon.nova-2-lite-v1:0`,
  `us.amazon.nova-2-lite-v1:0`, `global.amazon.nova-2-lite-v1:0` ACTIVE; a
  direct Converse call to `us.amazon.nova-2-lite-v1:0` returned `ok`.
- **Spec matching target models**: 1,000,000 context / 65,536 max output
  (Gemini 4 Argon 1,048,576 / 65,536; Claude Opus 5.5 1,000,000 / 128,000);
  $0.30/$2.50 per 1M global ($0.33/$2.75 US), cached input $0.075, vs Kimi
  list $4/$22.
- **Changes**:
  - `bedrock/proxy.yaml`: added `nova-2-lite` -> `bedrock/converse/us.amazon.nova-2-lite-v1:0`.
  - `harness/harness.py`: `KNOWN_LIMITS["nova-2-lite"]` = 1,000,000 / 65,536 with
    `reasoning: True` so Pi sends `reasoning_effort: high` (LiteLLM maps that
    to Nova 2 `reasoningConfig`; Nova reasoning is off by default). Dev-only
    model id; Kimi/target model paths unchanged.
- **Next**: restart proxy, verify `/v1/models` + tool-call round trip and
  reasoning, then one flagship pilot on Nova 2 Lite with frozen harness behavior.

- **D034 addendum (verified live)**: LiteLLM maps `reasoning_effort` to Nova 2
  `reasoningConfig`. Nova rejects `reasoning_effort: high` when a `maxTokens`
  cap is sent ("maxTokens must be unset ..."); `low` and `medium` accept the
  cap. Pi's `--thinking max` is therefore mapped to `medium` through
  `thinkingLevelMap` (`max`/`xhigh` -> `medium`), with `maxTokens` 65,536 kept.
  `/v1/models` already reports nova-2-lite 1,000,000 / 64,000.

- **D034 addendum 2 (invalid pilot)**: first Nova pilot
  (`alexandria-nova-2-lite-20261217-114155`) died in 4 s with 400 "maximum
  tokens you requested exceeds the model limit of 65535" because `maxTokens`
  was 65536; set to **65535** and moved the invalid run dir to
  `ple/runs-invalid/` (never ingested). Relaunched pilot as `nova2`.

## D035 — Return to Kimi K3.1; single-task focus; v9 targeted audit bullets — 2026-12-17

- **Access probe result**: OpenAI (GPT-5.x/6.x), Z.AI (GLM-5.3/5.4),
  Anthropic (Opus/Sonnet/Fable 5.x) and xAI (Grok 4.6/4.7) are all
  AccessDenied on this AWS account; AWS says contact Sales. Accessible capable
  models: Kimi K3.1 (only 1M/524k one, proven 0.3699 full-dev), Qwen3-VL-235B,
  MiniMax M2.5, Nemotron, Devstral, DeepSeek, Nova 2 Lite. So **Kimi K3.1 is the
  sole viable capability proxy** on Bedrock.
- **Budget/scope rule (user)**: AWS total cap $2k, ~$400 spent (~$1.6k left);
  GCP still capped. Focus on **one task: flagship `wind-diaphragm-shear`**;
  only occasionally run 2–3 tasks for generalization.
- **Current Kimi baseline** (v4 prompt + corrected 1M/524k limits): flagship
  0.1857 (v7), foundation 0.3531; full-dev v4 0.3699.
- **v9 change** (VERIFY prompt only, harness commit pending): targeted audit
  additions — (i) targeted fixes only, do not rewrite generator; (ii) apply
  specified load distributions and derive boundary normal directions
  (including re-entrant corners); omit neglected members from model and
  schedules; (iii) do not optimize cost before every hard constraint is
  satisfied; reopen final files and check populated, unit-consistent item
  tables. This directly addresses the v7 root cause without v8's broad
  regeneration instruction.
- **Hypothesis**: flagship > 0.1857 (ideally ≥0.257) with `G3_PIERS`, `F4/F5/F6`,
  `F9/F10/F12/F13`, `D1` improvements.
- **Falsification**: ≤0.1857 with same families → revert v9; prompt tuning on
  v4 audit exhausted, try structural workflow change (e.g., repeat audit) or
  accept 0.257-class ceiling.
- **Cost**: one flagship Kimi run (~$10–20).

## D036 — v9 result: 0.162 (falsified); revert audit prompt, align Kimi maxTokens to 65,536 — 2026-12-17

- **Run**: `alexandria-kimi-k3-1-20261217-121443` (`+v9-targeted-audit`),
  flagship `wind-diaphragm-shear`, 30.5 min, 25.8M in / 148k out.
- **Result**: **0.1619** vs v7 0.1857 / v4 0.257 — falsified per D035.
  `feasible_all_scenarios=False`, p=0.162, 16 wrong register rows
  (precision 0.686 vs v7 0.927).
- **What improved**: the targeted audit did fix the diagnosed model bugs:
  averaged wall loads replaced by panel/patch-varying consistent loads,
  N2/E2 inward normals corrected, S14 narrow leg omitted. `G3_PIERS`, `F4`,
  `D1_GOVERNING`, `F13` no longer fail.
- **What remained/new**: `F9_SHEAR_AGREE`, `F10_REACT_AGREE`, `F12_CHORD_AGREE`
  still fail; new `G11_EMBED_SPACING` + `F5_EMBED_CAPACITY` in every scenario
  (under-counted embeds) and `F6_OVERTURNING` in five; register wrong rows rose
  3→16 from regenerated citations. Falsified: targeted prompt edits keep
  causing regressions elsewhere.
- **Actions**: revert harness to validated v4 audit prompt (47135b2) and align
  Kimi dev `maxTokens` from 524,288 to **65,536** (verified accepted; matches
  Gemini 4 Argon's 65,536 and is below Claude Opus 5.5's 128,000) while keeping
  1,000,000 context. Commit pushed; v9 run ingested/tagged/labelled.

## D037 — v10: repeat the v4 audit pass (two fresh audit sessions) — 2026-12-17

- **Context**: prompt edits v9/v8 both failed; current Kimi config is v4 prompt
  + 1M/65,536 limits (maxTokens now aligned to final Gemini ceiling). Baseline
  to beat: v7 flagship 0.1857; best v4 flagship 0.257.
- **Change (structural workflow)**: run the validated v4 VERIFY session **twice**
  (second fresh session after the first audit), with no prompt changes. Each
  gets `VERIFY_MIN_SEC` time check; logs `pi: audit1:` / `pi: audit2:`.
- **Hypothesis**: the second independent audit catches residual failures left
  by the first (agreement families F9/F10/F12, embed count G11/F5, register
  wrong rows) → flagship >0.1857, ideally ≥0.257.
- **Falsification**: ≤0.1857 with the same failure families → revert to one
  audit pass; next move is a different workflow (separate read-only review then
  fix) or accept v4 ceiling.
- **Cost**: one flagship Kimi run with 2 audits (~1.3–1.5×).

## D038 — v10 (two v4 audit passes): 0.222, keeps — 2026-12-17

- **Run**: `alexandria-kimi-k3-1-20261217-131706` (`+v10-double-audit`),
  flagship, 33.0 min, 27.4M in / 209k out.
- **Result**: **0.2222**, p=0.556 (v7 0.464), precision 0.82 (9 wrong register
  rows), feasible_all=False. Beats D037's primary threshold (>0.1857) but not
  the 0.257 stretch target. **Keep.**
- **Improvement vs v7**: `G3_PIERS`, `D1_GOVERNING`, `F13_DRIFT` pass in six
  scenarios; F4/F5 now only W05/W08; F6 only 3 scenarios.
- **Remaining**: `G11_EMBED_SPACING` and `G14_SCHEDULE` fail all 7;
  `F9_SHEAR_AGREE`, `F10_REACT_AGREE` all 7; `F12_CHORD_AGREE` 5/7; F4/F5/F1
  in W08 (F4 W05). Register precision .82.
- **Next**: with double audit kept, next workflow candidate is a **separate
  read-only review pass before fixes** (or a final schedule-integrity pass)
  aimed at G11/G14 + register precision, run once on flagship.

## D039 — v11: add a final mechanical-integrity check pass — 2026-12-17

- **Context**: v10 (double v4 audit) kept at 0.222 (p .556). Remaining
  universal failures are mechanical: `G11_EMBED_SPACING` (under-counted
  embeds: 2 vs 3 on 12-ft panels, 3 vs 4 on 24-ft), `G14_SCHEDULE`
  (cost_rows 433,453 = 2× installed 216,727 — a TOTAL row was added to the
  item Cost sheet), plus register precision .82 (9 wrong rows) and residual
  agreement `F9/F10/F12`.
- **Change (workflow, not analysis prompt rewrite)**: after the two v4 audit
  passes, run a third short **mechanical-integrity** session (`INTEGRITY`):
  check every required sheet is populated/parseable; item schedules contain
  only item rows (remove appended TOTAL rows); verify every minimum-count
  formula exactly including +1/ceil terms; check register citations against
  source. Targeted fixes only.
- **Hypothesis**: clears `G11` and `G14` (hard/soft), raises register
  precision, and nudges p from .556 → ≥.65; flagship >0.222 (ideally ≥0.257).
- **Falsification**: ≤0.222 with G11/G14 still failing → revert integrity
  pass; next move is structural check inside the main audit or accept.
- **Cost**: one flagship Kimi run with 2 audits + 1 integrity pass.

## D040 — v11 (mechanical-integrity pass): **0.2603**, new best under aligned limits — 2026-12-17

- **Run**: `alexandria-kimi-k3-1-20261217-141428` (`+v11-integrity-pass`),
  flagship, 50.7 min, 28.3M in / 199k out.
- **Result**: **0.2603** (p=0.651; v10 0.222 / p=.556; v4 old-limits 0.257).
  New best. `feasible_all_scenarios=False`, objective raw 0.7476 unpaid;
  register precision 0.84 (8 wrong rows of 50); installed cost $229,294.54.
- **What the integrity pass fixed**: `G11_EMBED_SPACING` and `G14_SCHEDULE`
  now pass in all 7 scenarios — embeds corrected to `ceil(L/8)+1` (198 total),
  cost rows reconcile, no TOTAL row; `F5_EMBED_CAPACITY` cleared.
- **Remaining**: `G3_PIERS` regressed all 7 (was passing in v10), `F9/F10/F12`
  agreement all/some, `F6_OVERTURNING` in W02/W03/W06/W08, `F4_PIER_BASE` W05.
- **Verdict**: keep v11. Next: diagnose the G3 regression (likely Piers
  schedule row/width/k after re-propagation) and the agreement families; one
  flagship run at a time.

## D041 — Cleanup DeepSeek/Nova; v12: integrity pass must not alter geometry/analysis — 2026-12-17

- **Cleanup**: all 8 DeepSeek V3.2 baseline runs synced, ingested, tagged
  `+deepseek-v3.2-baseline` and labelled; Nova 2 Lite pilot synced, ingested,
  tagged `+nova-2-lite-pilot`, labelled `premature_done`. The invalid
  off-by-one Nova run remains in `ple/runs-invalid/`. Ledger status clean
  (0 unlabelled on newest run).
- **v11 result context**: 0.2603 new best; integrity pass fixed G11 (embed
  min-count formula) and G14 (cost rows reconcile, no TOTAL row), cleared F5,
  but rebuilt the Piers schedule and treated the opening interval as a pier
  leg → 85 rows vs 73 reference, G3_PIERS failed all 7 (12 unmatched).
- **v12 change (harness prompt of integrity pass only)**: mark geometry and
  analysis quantities read-only in the INTEGRITY session — do not rebuild or
  add/remove rows in pier/analysis schedules; keep existing geometry columns
  and analysis values; correct only governed fields (embed/tiedown counts,
  format, cost rows, register) and propagate those counts.
- **Hypothesis**: G11/G14 stay fixed and G3 recovers (p .651 → ≥.679, score
  ≥.272), with F6/F4/F9/F10/F12 still the remaining gaps.
- **Falsification**: ≤0.2603 or G3 still failing / G11/G14 lost → revert to
  v11; next move is post-integrity v4 audit pass.

## D042 — v12 (integrity read-only guard) falsified at 0.192; revert to v11 (0.260) — 2026-12-17

- **Run**: `alexandria-kimi-k3-1-20261217-152422` (`+v12-integrity-guard`),
  flagship, 20.0 min, 22.3M in / 203k out.
- **Result**: **0.1921**, p=0.480 (v11 p=.651, score .260). Falsified per D041.
  The read-only geometry instruction made the integrity session declare "no
  corrections were necessary": `G11_EMBED_SPACING` regressed (134 embeds, missing
  +1 term), `G3_PIERS` still failed, `D1_GOVERNING` regressed; F5/F6/F9/F10/F12
  remain; register precision .784.
- **Action**: reverted harness to v11 `f1e0aea` (best flagship .2603); v12 run
  ingested/tagged/labelled; D042 recorded.
- **Next structural candidate (v13)**: restore v11 integrity pass, then run one
  final validated v4 audit pass after it (audit1 → audit2 → integrity → audit3)
  to catch the Piers-geometry regression introduced by integrity while keeping
  its G11/G14 fixes.

## D043 — v13: post-integrity v4 audit pass — 2026-12-17

- **Context**: v11 (double v4 audit + integrity) is best at 0.2603; integrity
  fixed G11/G14 but its regenerated Piers table added opening-interval pier
  rows (G3 fail all 7). v12's read-only guard over-constrained integrity
  (0.192). Current harness restored to v11 f1e0aea.
- **Change (workflow)**: after the integrity pass, run one final validated v4
  VERIFY audit session (`audit1 → audit2 → integrity → audit3`). No prompt
  changes to the v4 audit; aim is to preserve G11/G14 and repair the Piers
  geometry/G3 regression.
- **Hypothesis**: flagship >0.2603 (goal ≥0.272: p .651 → ≥.679 with G3
  cleared), ideally keeping F6/F4/F9/F10/F12 improvements.
- **Falsification**: ≤0.2603 or G3 still failing / G11–G14 lost → revert to
  v11; then accept v11 and work on agreement/F6/F4 families separately.
- **Cost**: one flagship Kimi run with 3 audit sessions + integrity.

## D044 — v13 (post-integrity audit) falsified at 0.233; revert to v11 (0.260) — 2026-12-18

- **Run**: `alexandria-kimi-k3-1-20261217-155646` (`+v13-post-integrity-audit`),
  flagship, 114.7 min, 42.9M in / 280k out.
- **Result**: **0.2333**, p=0.583 (v11 p=.651, score .2603). Falsified per D043.
- **Good**: the post-integrity audit fixed the Piers regression — `G3_PIERS`,
  `G11_EMBED_SPACING`, `G14_SCHEDULE` all pass in every scenario now.
- **Why score fell**: other hard families worsened/increased — `F9_SHEAR_AGREE`,
  `F10_REACT_AGREE`, `F12_CHORD_AGREE` still fail all/most, `F6_OVERTURNING`
  in W02/W03/W06, `F4_PIER_BASE` in W02/W05, `F13_DRIFT_AGREE` in W02/W08;
  register 9 wrong rows/48, precision .8125; installed cost higher so
  O_raw .614 vs v11 .748.
- **Action**: reverted harness to v11 `f1e0aea` (best .2603); v13 run
  ingested/tagged/labelled; D044 recorded.

## D045 — v14: focused geometry/set-out reconciliation pass (keep v11, fix G3) — 2026-12-18

- **Context**: v11 best 0.2603; its only model-scope regression was G3_PIERS
  (integrity pass recreated Piers rows and treated opening intervals as legs,
  85 vs 73 reference). v13's full post-integrity v4 audit fixed G3/G11/G14 but
  regressed other families/cost → 0.233. v12's read-only guard made integrity
  a no-op → 0.192.
- **v14 change (workflow)**: restore v11 (audit1 → audit2 → integrity), then
  add a **focused GEOMETRY session** that reviews only geometry/set-out
  schedules against the governing as-built source and criteria: remove rows
  spanning openings or representing neglected elements; keep valid geometry,
  stiffness and all analysis quantities unchanged; keep counts/totals
  consistent. No generic re-audit of the whole package.
- **Hypothesis**: G3 clears while keeping v11's G11/G14 and its agreement/cost
  profile → p .651 → ≥.679, flagship ≥0.272.
- **Falsification**: ≤0.2603 or G3 still failing / G11 or G14 lost → revert to
  v11 and keep 0.2603 as best; then target agreement families only.
- **Cost**: one flagship Kimi run with 2 audits + integrity + geometry.

## D046 — v14 focused geometry pass: 0.217 (falsified); v11 0.260 remains best — 2026-12-18

- **Run**: `alexandria-kimi-k3-1-20261218-093813` (`+v14-geometry-pass`),
  flagship, 52.1 min, 38.2M in / 237k out.
- **Result**: **0.2175**, p=0.544 (v11 p=.651, .2603). Falsified per D045.
- **Good**: geometry pass fixed `G3_PIERS` (73 active piers, opening intervals
  removed), kept `G11_EMBED_SPACING`/`G14_SCHEDULE` passing, register precision
  improved .84→.952 (2 wrong rows/42).
- **Regressions**: `D1_GOVERNING` failed all 7 (design_basis governing table
  damaged by the geometry pass's edits); `F4/F5/F6` spread to more scenarios
  (F4 W02/W05/W06/W08/W10, F5 W02/W05/W08/W10/F6 six); `F1_DECK_CAPACITY` W08;
  F9/F10/F12 still all. Cost higher ($234k, O_raw .732).
- **Action**: reverted harness to v11 `f1e0aea` (best .2603); v14 run
  ingested/tagged/labelled; D046 recorded.
- **Lesson**: changing one stage can fix its target family while damaging
  unrelated deliverables; any focused pass must be constrained to its own
  file/rows and must not edit narrative/register/design-basis tables.

## D047 — v15: geometry pass constrained to geometry schedule rows only — 2026-12-18

- **Context**: v11 best .2603; its G3 failure came from fake pier rows spanning
  openings. v14 geometry pass fixed G3/G11/G14 and register precision (.952)
  but edited narrative/design-basis/register/cost and broke `D1_GOVERNING` and
  spread F4/F5/F6 → .217.
- **v15 change (relative to v11)**: keep v11 (audit1 → audit2 → integrity) and
  add a GEOMETRY session constrained to the geometry schedule sheet only:
  remove/correct geometry rows spanning openings or neglected elements; keep
  valid geometry/stiffness and each panel's embed/tie-down values on remaining
  rows; forbid editing design_basis, calculations, constraint_register, cost
  sheet, or any analysis value/schedule.
- **Hypothesis**: G3 clears while v11's G11/G14, D1, register and cost remain
  intact; p .651 → ≥.679, flagship ≥.272.
- **Falsification**: ≤.2603 or any of G11/G14/D1 lost → revert to v11 and stop
  adding sessions; then accept 0.2603 as the harness ceiling and focus on
  evidence/submission.

## D048 — v15 constrained geometry pass: 0.192 (falsified); but only agreement families failed — 2026-12-18

- **Run**: `alexandria-kimi-k3-1-20261218-105640` (`+v15-constrained-geometry`),
  flagship, 40.0 min, 44.9M in / 227k out.
- **Result**: **0.1921**, p=0.480 < v11 .651. Falsified per D047; reverted to v11.
- **Key signal**: constrained geometry pass removed S14-P2 only; **all constraint
  families except F9/F10/F12 passed** in every scenario — G3/G11/G14/D1/F4/F5/F6/
  F7/F8/F13 all passed. The low score came from register: recall_hard .636
  (v11 .818), rows 43, 10 wrong (precision .767), leaving many satisfied families
  unregistered. Agreement families F9/F10/F12 remain the only unsatisfied ones.
- **Implication**: the constraint geometry workflow is right; next work should
  (a) stop audits/integrity from losing register rows (register completeness),
  and (b) fix the residual F9/F10/F12 analysis agreement (load model/report).
- **Action**: reverted harness to v11 `f1e0aea` (best .2603); v15 run
  ingested/tagged/labelled; D048 recorded.

## D049 — v16: constrained geometry + final analysis-consistency pass — 2026-12-18

- **Context**: v15 (v11 + constrained geometry pass) showed all constraint
  families except `F9_SHEAR_AGREE`/`F10_REACT_AGREE`/`F12_CHORD_AGREE` passed,
  but register recall dropped and score was .192. v11 remains best .2603.
- **v16 change (workflow)**: keep the constrained geometry pass (fixes G3 only
  in geometry schedule) and add a final **ANALYSIS pass** that checks the
  analysis implementation against the criteria (mesh/idealisation, supports,
  exact piecewise spatial load distribution, inward boundary normals including
  re-entrant corners, all load cases/factors, reporting basis) and regenerates
  **only reported analysis schedule rows** (wall loads, diaphragm shears,
  chord forces, drifts, convergence) and repeated numeric values in the PDF;
  explicitly forbids changing geometry, design, connections/ties, cost,
  register, or design-basis governing table.
- **Hypothesis**: agreement families F9/F10/F12 clear while all other families
  (already passing in v15's design) stay passing; feasibility becomes true,
  score >>0.26.
- **Falsification**: ≤0.2603 or any previously passing hard family lost /
  agreement still failing → revert to v11.

## D050 — v16 (constrained geometry + analysis-consistency pass): **0.2651**, new best — 2026-12-18

- **Run**: `alexandria-kimi-k3-1-20261218-115349` (`+v16-analysis-pass`),
  flagship, 33.0 min, 39.3M in / 231k out.
- **Result**: **0.2651**, p=0.663 (v11 .651/.2603), register precision .896
  (5 wrong/48), recall_hard .909. New best; **keep v16**.
- **What improved**: analysis pass kept geometry/design/cost/register/DXF/
  design_basis unchanged and regenerated analysis schedules from a corrected
  model; `F9_SHEAR_AGREE`/`F10_REACT_AGREE`/`F12_CHORD_AGREE` still fail most
  scenarios (F10 only fails W10), F6 overturning W02/W08, F7 drift W02;
  E201 base util 1.036 and drift 0.594 exceed limits and are disclosed but
  design is protected by the pass (so feasibility remains false).
- **Verdict**: marginally better than v11; harness v16 `8a27846` kept.
  Next gap remains agreement (F9/F10/F12) and occasional F6/F7.

## D051 — v17: bounded design/connection fix pass before final analysis pass — 2026-12-18

- **Context**: v16 new best 0.2651 (p .663). Remaining failures: agreement
  F9/F10/F12 (F10 only W10), plus hard design exceedances F6 overturning
  (W02/W08), F7 drift (W02), disclosed drift 0.594 > 0.55, E201 base util 1.036.
  v16's analysis pass was forbidden from changing design.
- **v17 change (workflow)**: insert DESIGN pass after constrained geometry and
  before ANALYSIS: evaluate every hard design check with the criteria's own
  analysis/load cases; where demand exceeds capacity/limit, upgrade only the
  governing catalogue item with positive margin (stronger deck/chord/collector,
  embeds ≥ exact minimum, tie-down where required) within cost cap; keep
  geometry/set-out, governing table and register unchanged; propagate changed
  design/cost/schedules and recompute analysis values for final design.
- **Hypothesis**: F6/F7 (and any F1/F4/F5) clear while agreement/register stay
  at v16 levels → p ≥ .70, score ≥ .28, feasibility closer.
- **Falsification**: ≤0.2651 or F6/F7 remain / agreement/register worse →
  revert to v16.

## D052 — v17 design/connection fix pass: 0.203 (falsified); v16 0.2651 remains best — 2026-12-18

- **Run**: `alexandria-kimi-k3-1-20261218-133657` (`+v17-design-pass`),
  flagship, 45.6 min, 44.8M in / 285k out.
- **Result**: **0.2032**, p=0.508 (v16 p=.663, .2651). Falsified per D051.
- **Failures**: `G3_PIERS` and `D1_GOVERNING` regressed all 7, F4/F5/F6 spread
  widely, F9/F10/F12 remain, register recall .758/precision .792. The added
  design pass destabilised geometry/governing/register and cost; objective
  still unpaid (O_raw .681).
- **Action**: reverted harness to v16 `8a27846` (best .2651); v17 run synced,
  ingested, tagged `+v17-design-pass`, labelled; D052 recorded.
- **Stop rule**: no more added passes on the flagship for now — each additional
  session after v16 has hurt on single-run variance/regressions (v12–v17).
  Keep v16 (0.2651) as frozen harness; next work should be evidence/writeup or
  a controlled multi-repeat comparison, not more workflow layering.

## D053 — v18: concrete point-in-footprint inward-normal test in ANALYSIS pass — 2026-12-18

- **Diagnosis (breakthrough)**: v16 (best 0.2651) residual agreement failures
  were tested against reference variants; the v16 submitted reactions and
  stations match the reference **exactly (0.0 difference)** when only the
  `E2` line-load direction is flipped. So the sole remaining analysis bug is
  an inverted load direction on the E2 re-entrant boundary; all F9/F10/F12
  agreement failures follow from it. v16's analysis prompt said "derive inward
  normals" but the model still picked the wrong sign for E2.
- **Change (v18, ANALYSIS prompt only)**: require a programmatic
  point-in-footprint test for every boundary segment: offset a small distance
  along each candidate perpendicular and test whether it lies inside the
  roof/slab footprint polygon; inward is the inside one. Do it for every
  segment including re-entrant corners, never from line name/assumed sign;
  verify positive pressure acts along that inward normal.
- **Hypothesis**: E2 direction corrected → F9/F10/F12 agreement clear → p from
  .663 to ≥.78, score ≥.31 (before F6/F7 design limits). If F6/F7 also clear
  later, feasibility/objective may unlock.
- **Falsification**: ≤0.2651 or E2/other agreement failures persist → revert to
  v16.

## D054 — v18 point-in-footprint inward-normal test: 0.197 (falsified); revert v16 — 2026-12-18

- **Run**: `alexandria-kimi-k3-1-20261218-144256` (`+v18-footprint-normal`),
  flagship, 117.3 min, 48.0M? (tokens per results run), score **0.1968** vs v16
  0.2651. Falsified per D053.
- **Why**: the geometric point-in-footprint rule chose E2's geometric inward
  west, while the grader's reference applies E2 load via `-truth.normal = +x`
  (the compiled truth `wall_lines.E2.normal` is [-1,0]); so the E2 sign stayed
  opposite to reference. F9/F10/F12 persisted; F6/F7/F4/F1 spread; register
  recall .788 (41 rows). Objective still unpaid (O_raw .783).
- **Insight**: for E2 the governing sign is the wind-study/truth wall-line
  orientation convention, not naive interior geometry. Generic harness cannot
  hard-code E2; next sign check should follow the criteria/wind study's signed
  pressure-coefficient convention rather than a geometric inward test.
- **Action**: reverted harness to v16 `8a27846` (best .2651); v18 synced,
  ingested, tagged/labelled; D054 recorded.

## D055 — Wind E2 sign is a truth/grader convention mismatch; pivot to 2-task v16 generalization check — 2026-12-18

- **Document check**: WT-2026-07 §6.1 says "Positive [Cp] is toward the
  surface"; E2 at every azimuth has suction Cp (e.g. -0.49 at 45°) and
  EOR §6.5 says line load acts along the wall's inward normal. A doc-faithful
  implementation (v16) uses geometric inward (west) for E2; the grader's
  `truth.wall_lines.E2.normal = [-1,0]` is then negated to +x, so the grader
  reference effectively applies E2 opposite to the documented inward normal.
  v16 matches the reference **0.0 diff** only when E2 is flipped; v18's
  point-in-footprint geometric test therefore could not fix it (and hurt).
- **Conclusion**: F9/F10 agreement on wind dev is capped for a doc-faithful
  solver unless the grader's E2 sign is matched; hard-coding E2 is not
  acceptable. Stop prompt-chasing wind; accept v16 `8a27846` (0.2651).
- **Pivot (allowed occasional 2–3 task check)**: validate v16 on two other dev
  tasks in parallel — `roof-deck-design` and `heat-rejection-life-cycle-cost`
  — to see whether the v16 passes generalise and whether the true 8-task mean
  can move above the v4 0.3699 baseline.
- **Hypothesis**: v16 keeps/improves roof (.267) and heat (.057) vs v4; if
  either regresses badly, revisit passes; if both hold/improve, validate
  foundation and freeze v16 for GCP final tests.

## D056 — v16 generalizes: heat-rejection +0.279 (0.057→0.336), roof −0.031 (0.267→0.236) — 2026-12-20

- **Runs** (harness v16 `8a27846`):
  - `alexandria-kimi-k3-1-20261218-164632` → `heat-rejection-life-cycle-cost`
    **0.3357** vs v4 0.0571 (+0.279), 136.6 min, 441.0M in (438.3M cache) /
    455k out. Paper note: plants ANNEX 0.857, LAB 0.821; package_ok=False
    remains; reward .336.
  - `alexandria-kimi-k3-1-20261218-164632-2` → `roof-deck-design`
    **0.2357** vs v4 0.2667 (−0.031), 164.3 min, 111.2M in / 325k out.
    `mean_p` .589, `feasible_all=False`, O_raw .696; S04 gravity 227.5 psf vs
    177 capacity and snow-only drift .394 vs .300 disclosed unchanged.
- **Projected 8-task mean**: replace v4's wind/foundation/heat/roof with v16/v7
  results: (1.000+0.763+0.286+0.329+0.265+0.353+0.336+0.236)/8 = **0.446**
  (v4 0.3699; +0.076).
- **Cost warning**: heat run consumed 441M input tokens (mostly cache) and
  5 sessions; the v16 pass stack is expensive on long tasks (~2–2.7 h each).
  Keep for final only if budget allows, or trim sessions for shorter tasks.
- **Verdict**: v16 generalizes on heat (+0.279) and only slightly regresses
  roof; overall projected gain large. Next: validate one or two remaining
  tasks (data-center/lv/solar/les) or freeze v16 for GCP final.

## D057 — v16 validation on 2 remaining tasks: data-center-site-model + solar-supplemental-review — 2026-12-20

- **Why these two**: remaining unvalidated tasks on v16 are data-center
  (v4 1.000, 17 min), solar (v4 .286, 12 min), les-mesh (.329, 8 min),
  lv-cable (.763, 130 min), foundation (v7 .353, 96 min). Pick **data-center**
  to confirm the perfect ceiling does not regress under v16's five-session
  stack, and **solar** as a mid-score electrical review task with headroom;
  both are relatively short.
- **Runs**: two parallel runners on EC2, separate entry dirs `~/ple-bench-g3`
  (data-center) and `~/ple-bench-g4` (solar), harness v16 `8a27846`.
- **Hypothesis**: data-center stays near 1.0 (>0.9); solar ≥ v4 .286; if both
  hold/improve, projected 8-task mean stays ≥ .446 and v16 is validated on
  6 of 8 tasks (wind, roof, heat, data-center, solar + foundation v7 limits).
- **Falsification**: data-center <0.9 or solar <0.20 → v16 pass stack too
  expensive/risky on simple tasks; reconsider per-task pass configuration.

## D058 — v16 validation on data-center (1.000) + solar (0.571 vs .286) — 2026-12-20/21

- **Runs** (harness v16 `8a27846`):
  - `alexandria-kimi-k3-1-20261220-194036` → `data-center-site-model`
    **1.000** (v4 1.000; held), 20.9 min, 6.77M in / 253k out.
  - `alexandria-kimi-k3-1-20261220-194036-2` → `solar-supplemental-review`
    **0.5714** (v4 .2857; +0.286, doubled), 13.1 min, 6.25M in / 123k out.
- **Projected 8-task mean** (current best per task):
  data-center 1.000 + lv .763 + solar .571 + les .329 + wind .265 + foundation
  .353 + heat .336 + roof .236 = 3.853/8 = **0.4817** (v4 .3699, +0.112).
  5 tasks now validated under v16, foundation under v7 limits, lv/les still v4.
- **Hypothesis confirmed**: v16 keeps the ceiling (data-center 1.0) and lifts
  solar 2×; the pass stack is worth keeping as the frozen candidate. Both
  runs were fast (~13–21 min, 6–7M tokens) unlike heat/roof.
- **State**: both synced/ingested/tagged; figures regenerated; no labels needed
  (scores ≥.5). Harness v16 `8a27846`.

## D059 — v16 validation on last 2 tasks: lv-cable-sizing + les-mesh-resolution — 2026-12-21

- **Why**: only lv-cable (v4 .763, 130 min) and les-mesh (v4 .329, 8 min) lack
  v16 measurements; validating both completes the 8-task set under v16 so the
  projected mean (.482) is fully measured.
- **Runs**: two parallel runners on EC2, entry dirs `~/ple-bench-g5` (lv) and
  `~/ple-bench-g6` (les-mesh), harness v16 `8a27846`.
- **Risk**: lv was long under v4 (130 min); v16 adds sessions and may approach
  the 6 h task cap — if it times out, record the scored deliverable as-is and
  note the cost/time.
- **Hypothesis**: lv holds ≥.70, les-mesh holds/improves ≥.329 → measured 8-task
  mean ≈ .48.

## D060 — Last-2 v16 validation: les .512 (+.183), lv .258 (infra-aborted) — 2026-12-21

- **Runs** (harness v16 `8a27846`):
  - `…-20261220-234021-2` → `les-mesh-resolution` **0.5122** vs v4 .3293
    (+0.183, +56%), 28.6 min, 13.56M in / 101k out. Strong gain.
  - `…-20261220-234021` → `lv-cable-sizing` **0.2577** vs v4 .763. **Not a
    harness verdict**: the agent log shows repeated 400
    `Bedrock serviceUnavailableException` errors, 6 retries, then Pi stopped
    mid-thought (“...before regenerating only the analysis outputs”); the
    final analysis pass never completed. Earlier v4 scored .763 in 130 min.
    Label `premature_done` with note.
- **Measured 8-task picture (v16-vs-v4)**: data-center 1.000 (held), solar
  .571 (+.286), heat .336 (+.279), les .512 (+.183), wind .265 (+.008),
  roof .236 (−.031), foundation .353 (v7), lv .258 (infra-aborted; v4 .763).
  Strict measured mean with aborted lv = **0.441**; using v4 lv .763 /
  assuming rerun recovers = **0.5045**.
- **Action**: ingest/tag both `+v16-generalization`; figures; no change to
  harness (v16 stays frozen candidate). Next: switch flagship to
  `roof-deck-design` (v16 .236) and/or rerun lv once if budget desired.

## D061 — New flagship: `roof-deck-design`; v19 = final register-completeness pass — 2026-12-21

- **Flagship switch**: retire `wind-diaphragm-shear` from optimization (E2 grader
  sign convention caps agreement; D055). New flagship is **`roof-deck-design`**
  (`checks`, structural, detailed verifier), v16 baseline **0.236**, p .589,
  dtr: failures H05/H06 (chord/collector force agreement & S10 collector 61.5 >
  58 kip), H12 (28 zone cells inside framed opening), H19 (reported demands vs
  re-derived), S04 (18-gage deck area 34,992 vs 36,000 sf), S06 (SCR-N grid
  position not stated), S07 (governing scenario S04 vs re-derived S08);
  register misses H01/H05/H08/H11/H12/H15/H21 (recall .778, precision .986).
- **v19 change (workflow)**: after analysis, add a final **REGISTER** session
  operating on the constraint register file only: validate every cited
  doc/clause/number (remove/correct wrong rows, keep valid rows), and add
  missing governing requirements for families the design satisfies using exact
  document/clause/value—no other deliverable touched.
- **Hypothesis**: roof register recall .778 → ≥.95 with precision ≥.9, lifting
  p .589 → ≥.70 and score .236 → ≥.28 (new flagship gain).
- **Falsification**: ≤0.236 or precision drops below .85 / recall not improved
  → revert v19; next target roof's demanded/analysis mismatch H19/H05/H06.

## D062 — Rerun lv-cable-sizing after Bedrock 400 abort (v19) — 2026-12-21

- **Why**: previous v16 lv run aborted mid-analysis after repeated Bedrock 400
  `serviceUnavailableException`, scoring .258 vs v4 .763; not a harness verdict.
- **Run**: restart `lv-cable-sizing` on current harness v19 `89717b8`
  (v16 + register-completeness pass), entry `~/ple-bench-r2`, in parallel with
  the roof v19 flagship run (separate entry dir).
- **Hypothesis**: clean run recovers v4-class performance (≥.70; ideally ≥.763
  and register recall improved); no new Bedrock 400 abort.
- **Falsification**: score <.70 or another abort → record failure/infra limit;
  check lv-specific analysis/report regression.

## D063 — Bedrock Kimi outage invalidates v19 roof + lv rerun runs — 2026-12-21

- **Two runs launched** at 01:11–01:12 UTC: roof v19
  (`alexandria-kimi-k3-1-20261221-011152`) and lv v19 rerun
  (`…-011224`). Both died after repeated 400
  `Bedrock serviceUnavailableException` ("Bedrock is unable to process your
  request") with retries exhausted; scores 0.0, no valid deliverables.
- **Quarantined** both raw run dirs to `ple/runs-invalid/`; not ingested into
  the local ledger. A direct probe at 01:41 UTC also fails (us and global
  `moonshotai.kimi-k3.1` profiles) → provider/model outage, not a harness
  result. (Earlier v16 lv abort had the same exception.)
- **State**: harness v19 `89717b8` unchanged; roof baseline still .236 (v16);
  lv v4 .763; no active evals. Retry roof v19 + lv v19 when Kimi endpoint
  responds normally (small probe first).

## D064 — v19 register-completeness pass wins on new flagship `roof-deck-design` — 2026-12-21

- **Run**: `alexandria-kimi-k3-1-20261221-085953` (`+v19-generalization`),
  roof-deck-design flagship, 116.4 min, 175.2M in (173.7M cache) / 471k out.
- **Result**: **0.3357** vs v16 **0.2357** (**+0.100**, best roof); p .839 (v16
  .589). Register completeness pass worked: 149 populated rows (v16 72),
  recall_hard .889 (v16 .778), precision .987 (2 wrong rows); files other than
  register preserved byte-identical.
- **Remaining roof failures**: `H05`/`H19` (chord/collector reported vs
  re-derived forces; H1 227.5 vs 158.2 psf), `S02` (9 of 12 zone rectangles
  missing S-DECK-ZONE closed polylines in DXF); register misses H05/H08/H12;
  feasible_all=False, O_raw .709.
- **Also validated**: lv-cable v19 **0.849** vs v4 .763 clean; roof v19 +.100.
  v19 is a keeper (not just useful: raises two tasks). 8-task mean with roof
  .336: (1+.849+.571+.512+.336+.265+.353+.336)/8 = **0.5278**.

## D065 — v20: final DXF/drawing completeness pass (target roof S02) — 2026-12-21

- **Context**: v19 roof flagship .3357 (p .839; register recall .889, precision
  .987, 149 rows). Remaining failures: **S02** — 9 of 12 zone rectangles have
  no matching closed polyline on layer S-DECK-ZONE; plus H05/H19 reported-vs-
  rederived chord/deflection mismatches; register misses H05/H08/H12.
- **Change (workflow, DXF only)**: add DRAWING session after register:
  read plan-drawing requirements; verify required layers/content, every
  roof/deck zone rectangle as a closed polyline on the specified layer with
  correct coordinates/labels, grids/directions/ASD notes; add/correct only
  missing/malformed drawing entities; preserve valid drawing content and all
  other files; parse-check DXF.
- **Hypothesis**: S02 clears (p +0.036 → ≥.875, score .336 → ≥.35) without
  disturbing register .987 / analysis passes.
- **Falsification**: ≤.3357 or S02 persists / register or other families lost
  → revert v20; next attack H05/H19 analysis reconciliation.

## D066 — v20 roof run aborted at 3h22 (over-budget optimization); v19 remains best — 2026-12-21

- **Run**: `alexandria-kimi-k3-1-20261221-110802` (v20 `4973bb8`, roof
  flagship). Stopped at **3 h 22 min** when no new deliverables had appeared
  since 14:05 and the first-pass/audit stage was still in zone/deck
  optimization (`milp_search2.py`, `max_cover_milp.py`,
  `optimize_coupled_layout.py`); the new DRAWING pass never ran. Not a valid
  score; raw dir moved to `ple/runs-invalid/`, killed evals/containers.
- **Lesson**: v19 roof took 1h56; v20's audit-stage exhaustive optimization
  blew past 3h without reaching the register/drawing passes. Need a time-box
  or explicit "deliver/verify first, optimize cost only within a short budget"
  safeguard before retrying v20.
- **State**: harness reverted to validated v19 `89717b8` (roof .3357,
  lv .849; 8-task mean ≈.528); v20 `4973bb8` unvalidated; no evals running.

## D067 — v21: analysis definition-verification in ANALYSIS (roof H05/H19) — 2026-12-21

- **Diagnosis of v19 roof H05/H19** (from roof task/lateral report + agent's own
  trajectory):
  - **H19 deflection**: the agent's model computed both raw max total
    displacement and relative deformation (removing rigid translation/rotation)
    — e.g. S05 raw 1.428 in vs relative 0.318 in; reference re-derives 0.435 in.
    The final workbook reported the **raw** value (1.428), failing H19; the
    relative value is within tolerance.
  - **H05 chord force**: agent took the maximum force over all edge bars
    oriented with the load direction (e.g. 13.56 / 28.03 kip); the LAT report
    §8.2 defines chord lines as the **two perimeter lines parallel to the
    diaphragm span** (for an X load the Y-direction boundary lines), reference
    chord forces are 7.68 / 13.79 kip. The agent's chord values matched a
    different perimeter set (collector-like).
- **Change (v21, ANALYSIS prompt only, no extra session)**: require per-scalar
  definition verification: find the criteria clause defining each reported
  scalar; verify which members/lines count (chord lines only defined chord
  lines, collector only defined collector set), direction/amplification, and
  displacement datum (deflection relative to supports/frame line, not absolute
  or raw displacement); recompute/overwrite accordingly.
- **Hypothesis**: H05 and H19 clear (hard families) while register/other
  families stay → feasibility true → score jumps from .336 to ~0.8
  (0.4p + 0.6 O_raw).
- **Falsification**: ≤.3357 or H05/H19 remain → revert v21; next isolate roof
  analysis model differences (like wind E2).

## D068 — v21 definition verification: 0.3429 (p .857), new best; H05 chord + one uplift remain — 2026-12-21

- **Run**: `alexandria-kimi-k3-1-20261221-143928` (`+v21-definition-check`),
  roof flagship, 127.1 min, 108.3M in (107.0M cache) / 414k out.
- **Result**: **0.3429**, p .857 (v19 .839/.3357), register 141 rows,
  precision .979 (3 wrong). Feasible false; O_raw .710. New best (small).
- **Fixed vs v19**: S02 drawing now passes (zone polylines present);
  H19 deflection mismatches gone (reported relative deformation now in band).
- **Still failing**: H05 chord force every lateral scenario (reported
  14.17 vs 8.0; 16.90 vs 24.2; 28.82 vs 14.0 kip — wrong perimeter set /
  sign of direction); H19 uplift_demand on zone ZS reported 74.2 vs 67.92 psf;
  register misses H05/H08/H11.
- **Verdict**: keep v21 narrowly (.3429 > .3357), but definition prompt did not
  fix chord extraction; need an exact chord-line extraction fix (like wind E2
  diagnosis) and one uplift-demand formula check, then feasibility flips.

## D069 — v22: chord-line geometry + uplift combination formula in ANALYSIS — 2026-12-21

- **Diagnosis from v21** (.3429, p .857): final workbook still reported chord force
  equal to the collector value / maximum over edge bars aligned with the load
  (`14.17` vs ref 8.0 kip S05; `28.82` vs 14.0 S07/S10). Root cause in the
  agent's model: chord extraction loop took edge bars with `direction ==
  load_direction` instead of the chord lines parallel to the diaphragm span
  (perpendicular to the load axis). Reference `chord_force_kip` uses JY edge
  bars for X loads / GX edge bars for Y loads; collector is a different set.
  Also H19 zone ZS uplift reported 74.2 vs 67.92: difference 6.28 psf =
  0.9*(roofing 4.5 + deck self-weight ~2.48), i.e. the 0.9D / zone deck-weight
  resistance term was not applied for that zone.
- **v22 change (ANALYSIS prompt only, no extra session)**: add concrete
  geometric rule for chord lines (perimeter lines parallel to diaphragm span =
  perpendicular to load axis; X load -> Y-direction boundary lines; never alias
  chord and collector extraction) and exact term-by-term gravity/uplift load
  combination including per-zone deck self-weight, 0.9D resistance and GCpi
  term.
- **Hypothesis**: H05 chord force and H19 ZS uplift clear; all 21 hard families
  pass -> feasible_all true -> score jumps from .343 to ~.8.
- **Falsification**: <=.3429 or H05/H19 remain -> revert v22.

## D070 — v22 chord rule works (H05 cleared) but score .314 < v21 .343 — 2026-12-21

- **Run**: `alexandria-kimi-k3-1-20261221-165901` (`+v22-chord-uplift`), roof
  flagship, 121.0 min, 93.5M in / 450k out.
- **Result**: **0.3143**, p .786 (v21 .857/.3429). Falsified on score.
- **Win**: **H05 chord force fixed in all lateral scenarios** (scen failure
  list empty); chord-line geometric rule works.
- **Remaining**: H19 uplift Z02 reported 74.2 vs re-derived 67.92 psf (still
  missing 0.9D resist/zone deck-weight term), S07 governing scenario Z01
  reported S02 vs re-derived S08; register recall .852/precision .965 (v21
  .889/.979).
- **Action**: reverted harness to v21 `b1d7617` (best .3429); v22 synced,
  ingested, tagged/labelled. Next (v23): keep v22 chord rule + add explicit
  net uplift formula term-by-term + governing-scenario ratio recompute, and
  preserve v21 register quality.

## D071 — v23: combine v22 chord rule + explicit net-uplift formula, governing ratio, register restoration — 2026-12-21

- **Context**: v22 (.314) fixed H05 chord energy in all scenarios but H19 Z02
  uplift (74.2 vs 67.92 psf), S07 governing scenario (Z01 S02 vs S08), and
  register recall (.852 vs .889) dragged score below v21 (.343).
- **v23 changes (prompt details only, same sessions as v22)**:
  1. net uplift demand term-by-term: gross uplift from qh/GCp minus GCpi minus
     0.9*(actual zone deck self-weight + roofing dead load), floored at zero,
     max over zone cells;
  2. governing_scenario = scenario with largest demand/capacity ratio over all
     gravity/uplift/lateral shear checks per zone (not raw demand/gravity only);
  3. REGISTER pass must restore/cover every satisfied constraint family and
     preserve previously valid rows/values.
- **Hypothesis**: H05 stays cleared, H19 Z02 and S07 clear, register recall
  returns to ≥.88; all hard families pass -> feasible_all true -> roof score
  ~0.8 (from .343).
- **Falsification**: ≤.3429 or H19/S07 remain / register < .85 -> revert and
  accept v21; investigate deeper implementation discrepancy.

## D072 — v23: H05 chord fixed + uplift passed, but new regressions -> .271; revert v21 — 2026-12-22

- **Run**: `alexandria-kimi-k3-1-20261221-222343` (`+v23-uplift-governing`),
  roof flagship, 70.3 min, 83.1M in / 375k out.
- **Result**: **0.2714**, p .679 (v21 .857/.3429). Falsified per D071.
- **Wins**: H05 chord force passes all lateral cases; H19 ZS uplift passed
  (net uplift formula fixed).
- **New regressions**: H19 Z18-EAST gravity demand 160.94 vs 133.7 psf; H21
  drift bands shifted (MEP-PH-1 W 60–78.8 vs 41.2–60; SCR-N S 163.7–179.8 vs
  147.6–163.8; RTU-1 E 18.3–36 vs 36–53.7); S04 BOM support fasteners 8876 vs
  17752 and sidelap connectors 3639 vs 7278 (half); S07 governing Z18-EAST S04
  vs S08; register recall .852/precision .987.
- **Action**: reverted harness to v21 `b1d7617` (best .3429); v23 synced,
  ingested, tagged/labelled; D072 recorded.
- **Pattern**: roof prompt additions fix one analysis item while the next
  stochastic first pass/pass can regress others; v21's total .343 remains best.

## D073 — v24: narrow repair pass for chord_force_kip + uplift_demand_psf only — 2026-12-22

- **Context**: v21 best .3429; only H05 (chord) and H19 (ZS uplift) fail. v22
  chord rule and v23 uplift formula each fixed their target but their broad
  ANALYSIS prompt caused collateral regressions (H21/S04/gravity/governing).
- **v24 change**: keep v21 passes intact and add one final REPAIR session that
  may edit ONLY two reported fields:
  1. `chord_force_kip` rows in lateral/diaphragm schedule: recompute from final
     in-plane model over the defined chord lines (perimeter lines parallel to
     diaphragm span = perpendicular to load axis), not collectors/parallel edge
     set;
  2. `uplift_demand_psf` cells in zone summary: max over zone cells of
     max(negated q_h*(GCp-GCpi) where negative − 0.9*(zone actual deck
     self-weight for gage + roofing dead load), 0).
  Everything else (zones, design, DXF, PDF/md, register, BOM, governing
  scenario) must remain byte-identical.
- **Hypothesis**: H05/H19 clear with no collateral regressions -> all 21 hard
  families pass -> feasible_all true -> roof score ~0.8 (from .343); 8-task
  mean ~.59.
- **Falsification**: <=.3429 or H05/H19 remain -> revert to v21 and stop roof
  prompt iterations; move to freeze/evidence/submission.

## D074 — v24 narrow two-field repair: H05 + ZS uplift fixed, but gravity/governing regressed -> .329; revert v21, stop roof prompt tuning — 2026-12-22

- **Run**: `alexandria-kimi-k3-1-20261222-085852` (`+v24-narrow-repair`),
  roof flagship, 112.8 min, 89.2M in (87.7M cache) / 383k out.
- **Result**: **0.3286**, p .821 vs v21 .343/.857. Falsified per D073.
- **Wins**: H05 chord force passes all scenarios; H19 ZS uplift passes.
- **New regressions**: H19 Z01 gravity demand reported 227.48 vs 158.2 psf;
  S07 Z01 governing scenario S04 vs S08; register recall .889, precision .98,
  3 wrong (H05/H08/H11). The narrow REPAIR pass still let the fresh sessions
  re-derive other quantities differently.
- **Decision**: stop roof prompt iterations for good; restore **v21 `b1d7617`**
  (.3429 best valid roof). v24 synced, ingested, tagged, labelled
  `arithmetic_error`; D074 recorded.
- **Lesson**: across v21-v24 the same prompt fixes move one analysis family at
  a time; fresh-session stochastic re-derivation causes approximately equal
  collateral regressions, so further prompt tuning on one task overfits.

## D075 — Gemini 4 Neon offline configuration audit + vision capability fix — 2026-12-22

- **No GCP calls made**; verified against kit proxy source and Pi 1.1.0 source.
- **Reasoning**: `ple/kit/model_proxy/effort_default.py` injects
  `generationConfig.thinkingConfig.thinkingLevel = "HIGH"` into Gemini 3+
  native requests that set neither level nor budget, and adds highest
  `reasoning_effort` for other routes. Pi's pinned catalog lacks Gemini 4, so
  our `KNOWN_LIMITS` entry deliberately leaves `reasoning` unset: Pi then sends
  no `thinkingConfig`, the proxy supplies HIGH, and Pi avoids the token-budget
  path (`thinkingBudget`, rejected by Gemini 4 Argon with 400 per pi-opus
  README). Verified offline with a localhost mock Gemini endpoint that the
  request contains no `thinkingConfig`.
- **Bug found and fixed**: Pi downgrades every tool-result image to
  "(image omitted: model does not support images)" unless the model entry's
  `input` includes `"image"`. Our Gemini 4 entries inherited `input: ["text"]`
  from `UNKNOWN_MODEL`, which would blind Neon to drawings/photos. Added
  `input: ["text", "image"]` and the same image resize/max-request limits as
  Pi's Gemini 3.8 catalog entry (`GEMINI_IMAGE_LIMITS`) to all four Gemini 4
  entries. Offline `pi --offline --list-models gemini-4-neon` now reports
  `images yes`, `thinking no` (proxy supplies HIGH).
- **Files**: `harness/harness.py` (vision config only, Kimi path untouched),
  `harness/submission.yaml` model_api set to `google-cloud/gemini-4-neon`.

## D076 — Prices filled for Gemini models (official Model Garden page) — 2026-12-22

- Fetched `https://cloud.google.com/model-garden/pricing` on 2026-12-22 and
  filled standard Global USD/1M-token rates in `evidence/prices.json` for
  Gemini 4 Neon (3.00 / cache 0.15 / output 15.00), Hydrogen (1.50 / 0.075 /
  7.50), Carbon and Argon (4.00 / 0.20 / 20.00, post-Dec-1 rates), Gemini 3.8
  Flash (0.75 / 0.075 / 3.75 introductory through 2026-12-31; 1.50 / 0.15 /
  7.50 from 2027-01-01), and Gemini 3.1 Pro Preview (2.00 / 0.20 / 12.00).
- **Cost note**: Gemini 4 cache writes are listed as $3.75/M from 2027-01-12;
  pricing page also notes long-context (>200K input) rates for some Gemini
  families. Our Pi google provider reports uncached input and cache read
  separately, so a roof run's ~89M total input (87.7M cached) at Neon standard
  rates is roughly $23 in model tokens. Full 29-task Neon dev artifacts will
  need budget monitoring against the $300 GCP credit.

## D077 — Switch flagship to foundation-strategy; launch v21 baseline — 2026-12-22

- **Why switch**: roof best v21 .3429 and every further prompt change (v22-v24)
  fixed its target but caused collateral regressions; wind .265 retired for the
  grader E2 sign mismatch (D055); data-center is 1.000 ceiling. Roof and wind
  flagship tuning is exhausted.
- **New flagship**: `foundation-strategy` (checks-judge, 6 data-campus pads,
  deliverables spreadsheet + memo). Best recorded run is v7
  `alexandria-kimi-k3-1-20261216-162000-2`: score **.353125**, mean_p .883,
  register 1.0/1.0, 3/4 pads improved, but every pad fails the same hard
  families (F12/F14/F24/J2), so full_compliance=0 and the objective is gated to
  zero. v7 predates v16-v21 improvements, so v21 may already change this.
- **Hypothesis**: frozen v21 `47bbf27` on foundation-strategy should be >= .353
  and may clear some hard families through its definition/analysis passes.
- **Run policy**: single task only (no full dev set; no GCP). If v21 still
  misses hard families, make one generic hard-compliance verification change
  and A/B on this flagship; keep only if score improves.

## D078 — v21 foundation-strategy baseline: .420 (up from v7 .353); diagnose residual failures — 2026-12-22

- **Run**: `alexandria-kimi-k3-1-20261222-112943` (`+v21-foundation-baseline`),
  74.3 min, 108.8M in (107.1M cache) / 280k out.
- **Result**: **0.420383** vs v7 **.353125** (+.067). mean_p .914 (v7 .883),
  hard_pass_rate .5 (2/4 qualified pads fully compliant), register
  recall/precision 1.0/1.0 (85 rows). Confirms v21 improvements transfer to
  the new flagship.
- **Residual failures**:
  - All pads fail **D2**: `afi_100yr_F_days` 556, frost 42, superseded 1951 /
    416 are correct, but `afi_product_period` was written
    "1981-2010 normals period" while the grader compares it to canonical
    `"1981-2010"` (space-stripped exact string).
  - All pads fail **J2**: narrative adopts 1/500 and says "any competing
    bridge-manual movement criterion were rejected" but does not explicitly
    name/reject the FHWA shallow-foundations bridge criterion (0.004), so the
    judge requires an explicit rejection quote.
  - **CR-P4** fails hard **F02** (bearing capacity) and **D3** (chose SPREAD;
    truth gold has IMPROVED_SPREAD at ~$40.4k vs our improved estimate
    $53.4k — improved alternative was not optimized down to a compliant
    cheaper design).
  - **CR-P6** fails hard **F05** (total settlement slightly exceeds 1.0 in).
- **Diagnosis**: remaining issues are generic process gaps, not task-specific
  knowledge: exact schema/identifier conformance, explicit naming/rejection
  of competing criteria, full optimization of BOTH alternatives before
  selecting, and hard-check verification margin for the selected design.
- **Next**: v25 generic prompt additions (exact JSON identifiers; explicitly
  reject competing criteria with numbers; optimize both alternatives and
  verify all hard checks/margins before packaging), then one A/B run on
  foundation-strategy.

## D079 — v25: generic full-alternative optimization + exact identifiers + competing-criteria rejection — 2026-12-22

- **Context**: foundation-strategy v21 baseline scored .420 (D078). Residual
  failures are generic process gaps: all pads fail D2 (non-canonical
  `afi_product_period` string), all fail J2 (competing FHWA bridge movement
  criterion not explicitly rejected with its 0.004 value), CR-P4 fails F02/D3
  because its improved alternative was not optimized to a compliant cheaper
  design before choosing SPREAD, and CR-P6 fails F05 (settlement > 1 in).
- **v25 change**: extend the generic VERIFY pass with three task-agnostic
  rules:
  1. never compare an unoptimized alternative; optimize every alternative to
     its own compliant best-objective design over all allowed discrete
     variables, and re-check every hard limit on the selected design with
     positive margin;
  2. copy structured identifiers/periods/edition labels/enums/schema values
     exactly as governing sources and templates define them, without appended
     words, and validate required JSON fields;
  3. when adopting a criterion, explicitly name and reject competing criteria
     from other referenced sources with their numeric limits and why they do
     not govern.
  No task names, answers, clauses, or numbers are hard-coded.
- **Hypothesis**: clears D2/J2 on all pads and the P4/P6 hard failures so all
  scored pads reach G=1; foundation score rises from .420 toward ~.65-.75.
- **Falsification**: <= .420 or D2/J2/P4/P6 failures remain -> revert v21.

## D080 — v25 foundation: .331 < .420, 5h58m cap; D2/D3/campus optimization worked, hard families regressed -> revert v21 — 2026-12-23

- **Run**: `alexandria-kimi-k3-1-20261222-125919` (`+v25-exhaustive-opt`),
  foundation-strategy, **21,515 s = 5 h 58 min 35 s** (hit near 6h cap),
  325.1M in (323.7M cache) / 344k out.
- **Result**: **0.33125** vs v21 **0.420383**. Falsified per D079.
- **What worked**:
  - **D2 cleared on all pads** (`afi_product_period` canonical "1981-2010");
  - **D3 cleared on all pads**, campus selection fixed to gold's four improved
    pads CR-P1/P2/P4/P6;
  - candidate cost **$372,412** vs lower bound $366,971 (very close to
    optimal); register recall/precision 1.0/1.0 (80 rows).
- **What regressed**: hard_pass_rate 0 (v21 .5): F02 0, F03 .25, F18 .25,
  F19 .25, F24 0 across pads; P6 also F05; J2 still failed (narrative did not
  explicitly name/reject FHWA 0.004). The exhaustive re-optimization consumed
  nearly all 6h and left deliverables internally inconsistent / hard families
  failing; mean_p .828 vs v21 .914.
- **Decision**: revert to **v21 + Gemini vision `47bbf27`** (.420 best
  foundation; roof .343 best; overall best-valid mean ~.537 on 8-task subset).
  Exhaustive alternative optimization is too expensive and destabilizing as a
  generic pass; do not repeat.

## D081 — Freeze harness at v21 (`47bbf27`, incl. Gemini 4 vision config); validate on wind + heat — 2026-12-23

- **Decision**: harness is frozen at **v21 `47bbf27`** (best validated:
  foundation .420, roof .343, lv .849, data-center 1.000, solar .571,
  les .512, heat .336, wind .265 → 8-task best-valid mean ~.537). v25
  exhausted optimization was falsified (D080); no more harness/flag-ship
  prompt changes for now.
- **Validation run**: frozen v21 on `wind-diaphragm-shear` and
  `heat-rejection-life-cycle-cost` (two tasks, one eval invocation) on AWS
  Kimi to confirm the frozen harness behavior on tasks not re-run since v16.
- **Expected**: wind around its validated ~.265 (D055 grader sign mismatch
  remains, no tuning), heat around its v16 ~.336; any regression below those
  flags a frozen-harness issue to diagnose. No full dev set, no GCP spend.

## D082 — Frozen v21 check on wind + heat: .106 / .267; wind reporting regression, heat near v16 — 2026-12-23

- **Run**: `alexandria-kimi-k3-1-20261223-094355` (`+v21-freeze-wind-heat`),
  harness v21 `47bbf27`, 2 tasks run sequentially (~2 h 03 min task time).
- **wind-diaphragm-shear**: **0.212698** (51.2 min, 52.1M in / 51.0M cache /
  289k out) vs v16 best **.26508**.
  - `O_raw` .734 vs .747 (design essentially same); regression is compliance:
    mean_p .532 vs .663, register precision .638 with **21 wrong rows / 58**,
    13 requirement families unregistered in every scenario, and
    F9_SHEAR_AGREE/F10_REACT_AGREE/F12_CHORD_AGREE fail in every scenario
    (known wind grader E2 sign issue, D055; register pass v19-v21 over-edits).
  - Wind stays retired; no wind-specific tuning.
- **heat-rejection-life-cycle-cost**: **0.321429** (72.1 min, 91.0M in /
  89.2M cache / 311k out) vs v16 **.33571**.
  - Paper reward .321 vs .336; grader combined .194 vs .211; mean_O 0 both
    (`package_ok=False` both). Plant tuples: ANNEX .857→.786 (checks loss),
    LAB unchanged (.821/.8). Slight regression only; no hard feasibility.
- **Action**: keep harness frozen at v21 `47bbf27` (8-task best-valid mean
  ~.537; replaces prior wind/heat bests only for reporting, not tuning);
  run synced, ingested, tagged, both tasks labelled `scope_miss`; no code
  change; no GCP spend.

## D083 — Continue frozen v21 validation: solar-supplemental-review + les-mesh-resolution — 2026-12-23

- Harness frozen at **v21 `47bbf27`** (unchanged).
- Two remaining 8-task-subset tasks not yet re-run under v21:
  `solar-supplemental-review` (rubric, best v16 .571429) and
  `les-mesh-resolution` (rubric, best v16 .512195). Chosen for quick runtime
  and coverage of the rubric-graded tasks.
- **Expected**: near those bests; any material drop diagnoses a frozen-v21
  regression. No full dev set, no GCP spend.

## D084 — Frozen v21 validation: solar .461, les .656 (les +.144 new best) — 2026-12-23

- **Run**: `alexandria-kimi-k3-1-20261223-122743` (`+v21-freeze-solar-les`),
  harness v21 `47bbf27`, two rubric tasks run sequentially (~21.3 + 14.1 min).
- **solar-supplemental-review**: **0.92208**, 16.9M in / 16.2M cache / 142k
  out vs v16 best **.57143** (**+0.351**, new best). Rubric judge result.
- **les-mesh-resolution**: **0.39024**, 16.5M in / 15.6M cache / 130k out vs
  v16 best **.51220** (−.122 regression). Labelled `scope_miss`.
- **Action**: keep frozen v21 `47bbf27`; run synced/ingested/tagged; D084.
  Current 8-task best-valid mean improves to ~.581 (solar .922 replaces .571;
  foundation .420 replaces .353).

## D085 — Correction to D084 task-score mapping — 2026-12-23

- D084 initially swapped the two task scores when reading the run's top-level
  mean (0.656161). Correct per-task values from `results.json`:
  **solar-supplemental-review = 0.922078** (new best, +.351 over v16 .571429)
  and **les-mesh-resolution = 0.390244** (−.122 vs v16 .512195).
- Corrected the `solar` label (removed) and labelled `les` `scope_miss`.
- Current 8-task best-valid mean: **(1.000 + .848973 + .922078 + .512195 +
  .342857 + .335714 + .265079 + .420383) / 8 = 0.58091**.

## D086 — Continue frozen v21 validation: data-center-site-model + lv-cable-sizing — 2026-12-23

- Remaining 8-task-subset tasks not re-run under v21:
  `data-center-site-model` (checks, v16 best 1.000) and `lv-cable-sizing`
  (checks-judge, v19 best .848973).
- Harness frozen at v21 `47bbf27`; single invocation, sequential Harbor
  concurrency per default resource sizing. No full dev set, no GCP spend.

## D087 — Frozen v21 validation: data-center 1.000 confirmed, lv .354 regression — 2026-12-23

- **Run**: `alexandria-kimi-k3-1-20261223-132448` (`+v21-freeze-dc-lv`),
  harness v21 `47bbf27`.
- **data-center-site-model**: verifier reward **1.000** (841 s, 2.70M in /
  2.48M cache / 150k out) — matches v16 best 1.000. Note: while the run was
  still partial, `results.json` transiently showed top-level 0.5; the final
  verifier reward is 1.000.
- **lv-cable-sizing**: **0.354286** (3,734 s = 62.2 min, 85.9M in / 84.7M
  cache / 356k out) vs v19 best **.848973** (−.495).
  - `combined_score .3138`, mean_p .886, register recall/precision 1.0/1.0
    (161 rows), sheet agreement 1.0, but **hard_pass_rate 0 /
    full_compliance 0**: families F21, D3, J1, J2 fail on every item;
    package total $160,317 vs reference $150,679 (certified bound $35,994;
    naive $185,680), so objective credit is zero.
  - Labelled `scope_miss`.
- **Action**: keep frozen v21 `47bbf27`; run synced/ingested/tagged. 8-task
  best-valid mean stays **.581** (data-center 1.000; lv best remains v19
  .848973). Note the v21-vs-v19 lv gap: v19's relative improvements to lv
  did not all persist through v21, or this run's tray/chain/hard compliance
  search missed; no lv-specific tuning now.

## D088 — Last 8-task subset validation under frozen v21: roof-deck-design — 2026-12-23

- Remaining task of the 8-task subset: `roof-deck-design` (checks, v21 best
  .342857 recorded 2026-12-21 under v21 code). Re-run on the frozen harness
  `47bbf27` (v21 + Gemini 4 vision config) to confirm reproducibility.
- Single task only; no harness change; no full dev set; no GCP spend.

## D089 — Correct multi-task score extraction; full run stats audit — 2026-12-23

- For multi-task `results.json`, the top-level `score` is the **mean over the
  requested tasks** (including unscored/`not run` placeholders during partial
  runs), while each `tasks[]` entry carries that task's own score. Correct
  per-task numbers:
  - wind+heat `20261223-094355`: wind **.212698**, heat **.321429**, mean .267064
    (D082 text/labels corrected here);
  - solar+les `20261223-122743`: solar **.922078**, les **.390244**, mean
    .656161 (D085);
  - data-center+lv `20261223-132448`: data-center **1.000**, lv **.354286**,
    mean .677143 (D087).
- **Frozen v21 8-task validation mean** (latest v21 run per task, roof pending
  rerun so using 2026-12-21 roof .342857): **0.495497**.
- **8-task best-valid mean** (best score per task across all versions):
  **0.580910** (data-center 1.000, solar .922078, lv .848973, les .512195,
  foundation .420383, roof .342857, heat .335714, wind .265079).
- Template 29-task baseline: .491242.

## D090 — Frozen v21 roof replay .271; 8-task frozen validation matrix complete — 2026-12-23

- **Run**: `alexandria-kimi-k3-1-20261223-145727` (`+v21-freeze-roof`),
  harness v21 `47bbf27`, roof-deck-design single task, 36.1 min, 67.3M in /
  66.15M cache / 305k out.
- **Result**: **0.271429** vs v21 best **.342857** (2026-12-21) and template
  roof .285714. mean_p .679, feasible false, O_raw .6994; register recall
  .778 / precision .973 (4 wrong of 146). Residual failures: H19 Z03 uplift
  32.3 vs 26.83 psf; S07 Z01 governing S02 vs S08. Replay stochasticity
  produced different failures than the v21 best run (H05/H19).
- **Frozen v21 8-task validation matrix complete**:
  data-center 1.000, solar .922078, foundation .420383, les .390244,
  lv .354286, heat .321429, wind .212698, roof .271429 →
  **mean 0.486568**.
- **Best-valid 8-task mean across mixed versions: 0.580910**
  (data-center 1.000, solar .922078, lv .848973, les .512195,
  foundation .420383, roof .342857, heat .335714, wind .265079).
- **Template 29-task baseline**: .491242.
- Action: keep frozen v21; run synced/ingested/tagged/labelled; figures update.

## D091 — Run v19 on the six remaining 8-task-subset tasks — 2026-12-23

- **Why**: v19 has only roof (.335714) and lv (.848973) measured; to compare
  v4/v16/v19/v21 fairly, run v19 on the remaining six subset tasks:
  data-center-site-model, solar-supplemental-review, les-mesh-resolution,
  wind-diaphragm-shear, foundation-strategy, heat-rejection-life-cycle-cost.
- **Harness**: v19 commit `89717b8` (harness.py sha256 a476606a...), Kimi K3.1
  via AWS proxy, one invocation; no full 29-task dev set; no GCP spend.
- **Expected**: direct 8-task means for v19 vs v21/v16/v4; if v19 is stronger
  overall, consider freezing v19 (+Gemini vision config) for submission.

## D092 — v19 six-task validation complete: v19 8-task mean .5381 > v21 .4866; v19 emerges as best single-version harness — 2026-12-24

- **Run**: `alexandria-kimi-k3-1-20261223-155820` (`+v19-generalization-6`),
  harness v19 `89717b8`, 6 tasks, ~7 h 20 min sequential (~Yun 2026-12-23/24).
- **Per task (v19)**:
  - data-center **1.000** (23.2 min)
  - solar **.870130** (15.8 min)
  - les **.304878** (15.8 min)
  - wind **.250794** (43.5 min)
  - foundation **.3375** (87.8 min; 192.2M in)
  - heat **.357143** (254.1 min = 4.24 h; **717.2M in** — new best, vs v16 .3357/v21 .3214)
  - together with prior v19 roof **.335714** and lv **.848973**
  - **v19 full 8-task mean = 0.538142**.
- **Version comparison (full 8-task subsets)**:
  - v4 **.369866**
  - v16 **.441365** (8 with v7 foundation carry-forward; .453970 over 7)
  - **v19 .538142 (best single version, all 8 measured)**
  - v21 frozen **.486568** (latest; .495497 using best v21 roof .342857)
- **Best-valid mixed-version mean** rises to **.583589** (heat v19 .357143 replaces v16 .335714).
- **Diagnosis**: v21 definition pass helped solar (.922 vs .870), foundation
  (.420 vs .338), les (.390 vs .305), roof best .343 vs .336; v19 register
  pass + v16 analysis wins lv (.849 vs .354) and heat (.357 vs .321) and wind
  (.251 vs .213), giving v19 the best complete 8-task mean.
- **Action**: restored EC2 harness.py to v21 backup for now; consider freezing
  **v19 + Gemini 4 vision config** for final submission (decision pending).
  Run synced/ingested/tagged; 4 failing labels added (`scope_miss`).

## D093 — Freeze harness at v19 + Gemini 4 Neon vision config (`928a80e`) — 2026-12-24

- **Decision**: switch frozen submission harness from v21 to **v19**
  (`89717b8` + Gemini 4 vision config fix, new commit **`928a80e`**) because
  v19 has the best complete 8-task validation mean **.538142** vs v21
  .486568 frozen (.495497 best-v21 roof); v19 wins lv .849 vs .354, heat
  .357 vs .321, wind .251 vs .213, roof .336 vs .271; v21 definition pass
  wins solar/foundation/les/best roof but not overall.
- **Config**: `submission.yaml` model_api `google-cloud/gemini-4-neon`;
  Gemini 4 vision input + resize limits retained (Pi `input: text,image`);
  `reasoning` left unset (proxy injects thinkingLevel HIGH). Verified offline
  with mock Pi (`images yes`) and `./x validate`/`./x build`; synced to EC2.
- **Next**: final artifact generation with Neon still needs GCP setup and a
  budgeted subset; writeup/evidence to be completed before submission.

## D094 — EC2 storage + GCP/Neon instance readiness — 2026-12-25

- **Storage**: created 1 TB gp3 EBS volume `vol-0cb725ab018e6c73a` in
  us-east-1a, attached to i-004af49322ccf63af (`/dev/sdf` -> `/dev/nvme1n1`),
  formatted ext4 label `ple-data`, mounted at `/data` (956G free) with fstab
  UUID persistence; Docker data-root moved to `/data/docker`.
- **GCP/Neon on EC2**: copied ADC credentials to
  `~/.config/gcloud/application_default_credentials.json` (0600); synced
  frozen harness `928a80e`, queue scripts; EC2 `~/ple.env` set
  `MODEL_PROXY_URL=http://localhost:4100`, `VERTEXAI_PROJECT=physical-engineering`,
  `JUDGE_MODEL=gemini-3.8-flash`. Started kit Vertex proxy on :4100 while
  Bedrock proxy remains on :4000.
- **Smoke tests**: direct `gemini-4-neon` returned OK (2.9 s through proxy);
  `gemini-3.8-flash-judge` returned OK; `claude-opus-5-5` judge failed 429
  `Quota exceeded ... base model anthropic-claude-opus` (project quota 0), so
  local judge uses Gemini 3.8 Flash. EC2 `./x check` PASSED model/listen/smoke/
  MCP (Neon 2.9 s, smoke 4939/142, MCP 16716/750), only old-artifact warnings;
  ready to submit. Queue not started yet.
