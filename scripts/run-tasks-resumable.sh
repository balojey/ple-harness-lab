#!/usr/bin/env bash
# Run tasks one at a time, skipping any already measured, so a power-off costs
# at most the task in flight.
#
#   scripts/run-tasks-resumable.sh kimi-k3.1 wind-diaphragm-shear,roof-deck-design
#
# Each task is a separate `eval/run.py --tasks <one>` invocation (its own run
# directory). Progress is recorded in runs-logs/done-<model>.txt, which is
# checked before every task. Delete that file to force a full re-run.
set -euo pipefail
cd "$(dirname "$0")/.."

MODEL=${1:?usage: run-tasks-resumable.sh <model> <task-id[,task-id...]>}
TASKS=${2:?usage: run-tasks-resumable.sh <model> <task-id[,task-id...]>}
SLUG=$(printf '%s' "$MODEL" | tr -c 'a-z0-9' '-' | sed 's/^-*//; s/-*$//')
STATE="runs-logs/done-$SLUG.txt"
mkdir -p runs-logs
touch "$STATE"

measured() {
  python3 - "$1" <<'PY'
import json, pathlib, sys
task = sys.argv[1]
runs = sorted(pathlib.Path("ple/runs").glob("alexandria-*"),
              key=lambda p: p.stat().st_mtime, reverse=True)[:4]
for run in runs:
    f = run / "results.json"
    if not f.is_file():
        continue
    for row in json.loads(f.read_text()).get("tasks", []):
        if row["id"] == task and row.get("measured"):
            sys.exit(0)
sys.exit(1)
PY
}

IFS=',' read -ra LIST <<< "$TASKS"
for t in "${LIST[@]}"; do
  if grep -qx "$t" "$STATE" 2>/dev/null; then
    echo "== skip $t (already measured)"
    continue
  fi
  echo "== task $t   $(date -u +%FT%TZ)"
  scripts/run-dev-model.sh "$MODEL" "$t" || true
  # record on the evidence (measured), not on eval's exit code: eval exits 1 for
  # warnings even when the task was measured
  if measured "$t"; then
    echo "$t" >> "$STATE"
    echo "== done $t"
  else
    echo "!! $t ran but is not measured; not recording it"
  fi
done
echo "== completed: $(tr '\n' ' ' < "$STATE")"
