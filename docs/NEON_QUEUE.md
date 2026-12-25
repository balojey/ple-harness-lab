# Neon 29-task artifact queue

Harness frozen at **v19 + Gemini 4 vision config** (`928a80e`), declared model
`google-cloud/gemini-4-neon`.

- Queue: `scripts/neon_queue.txt` (all 29 dev-set tasks, exact match)
- Runner: `scripts/run-neon-queue.sh`
- State log: `runs-logs/neon-queue-state.tsv`
- Per-task logs: `runs-logs/neon-<task>.log`

## Order (safety-first)

1. **Cheap tested high-value first** — `data-center-site-model` (~$3),
   `solar-supplemental-review` (~$7), `les-mesh-resolution` (~$7). First task
   gives a compliant committed artifact in ~15 min; first three cost ~$17.
2. **Rubric tasks expected cheaper** — backfeed, permission-to-operate,
   fire-test memo, landscape revision, fill compaction, engineers estimate,
   footing settlement, emergency spillway, fire-solve convergence, shoring,
   pre-application response, solar-witness.
3. **Remaining checks / other tasks** — cooling flush, frame extension,
   division 26, device takeoff, mv conveyance, seismic diaphragm, then known
   `lv-cable-sizing` (~$15, v19 .849), `wind-diaphragm-shear` (~$16),
   `roof-deck-design` (~$18), eor review, data-hall MEP routing ×2.
4. **Expensive outliers last** — `foundation-strategy` (~$44, v19 .338),
   `heat-rejection-life-cycle-cost` (~$121, v19 .357).

Estimated costs use Neon Global standard rates ($3/M input, $0.15/M cached
input, $15/M output) applied to our measured token counts for tested tasks;
untested task costs are unknown and monitored per task.

## Tangible-submission safety

- The runner archives the old template `artifacts/` outside the repo (they are
  not compliant; backup path is printed) and commits the clean removal before
  the first task.
- It runs **one task per `eval/run.py` invocation**, so export is atomic per
  task.
- After every finished task it commits `harness/artifacts/<task>` + updated
  `manifest.json` to the harness repo. At any point after the first task there
  is a valid, compliant, committed artifact set to submit even if Neon is
  suspended by a failed threshold charge.
- If a task fails to produce artifacts (e.g. billing suspension), the queue
  stops and leaves all previous commits intact.
- Already-completed tasks (present in `manifest.json`) are skipped on resume.
