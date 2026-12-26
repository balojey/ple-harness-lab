#!/usr/bin/env bash
# Run the Neon artifact queue one task at a time, exporting and committing
# artifacts after each finished task so a threshold/payment stop never leaves
# the submission without the tasks completed so far.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
HARNESS="$ROOT/harness"
QUEUE="$ROOT/scripts/neon_queue.txt"
ENV_FILE="${PLE_ENV:-$HOME/ple.env}"
LOG_DIR="$ROOT/runs-logs"
STATE="$LOG_DIR/neon-queue-state.tsv"
mkdir -p "$LOG_DIR"
export PATH="$HOME/.local/bin:$PATH"

# Load env (MODEL_PROXY_URL/KEY, VERTEXAI_PROJECT, etc.) for eval and checks.
set -a
# shellcheck disable=SC1090
. "$ENV_FILE"
set +a
[ -n "${MODEL_PROXY_URL:-}" ] || { echo "MODEL_PROXY_URL missing in $ENV_FILE" >&2; exit 2; }
if ! curl -sf -H "Authorization: Bearer ${MODEL_PROXY_KEY:-}" "$MODEL_PROXY_URL/health" >/dev/null; then
  echo "Vertex model proxy is not healthy at $MODEL_PROXY_URL." >&2
  echo "Start it with: (set -a; . $ENV_FILE; set +a; nohup ple/kit/model_proxy/start.sh > /tmp/opencode/vertex-proxy.log 2>&1 &)" >&2
  exit 2
fi
# Judge for rubric/checks-judge tasks: valid google-cloud model served by the kit proxy.
export JUDGE_MODEL="${JUDGE_MODEL_OVERRIDE:-gemini-3.8-flash}"

MODEL=$(sed -n 's/^model_api: *//p' "$HARNESS/submission.yaml" | head -1)
[ "$MODEL" = "google-cloud/gemini-4-neon" ] || { echo "unexpected submission model_api: $MODEL" >&2; exit 2; }

# If existing artifacts are not Neon outputs for this frozen harness, archive
# them outside the repo and commit the removal so the first run starts clean.
if [ -f "$HARNESS/artifacts/manifest.json" ]; then
  OLD_MODEL=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["harness"].get("model_api",""))' "$HARNESS/artifacts/manifest.json" 2>/dev/null || true)
  if [ "$OLD_MODEL" != "$MODEL" ]; then
    BK="$HOME/ple-artifacts-pre-neon-$(date -u +%Y%m%d-%H%M%S)"
    echo "Archiving old artifacts ($OLD_MODEL) -> $BK"
    mv "$HARNESS/artifacts" "$BK"
    git -C "$HARNESS" add -A -- artifacts
    git -C "$HARNESS" -c user.name="PLE team" -c user.email="team@local" commit -q -m "queue: remove pre-Neon template artifacts (backup $BK)"
  fi
fi
if [ -n "$(git -C "$HARNESS" status --porcelain)" ]; then
  echo "harness working tree is dirty; commit or clean it before running the queue:" >&2
  git -C "$HARNESS" status --short >&2
  exit 2
fi

TOTAL=0.0
DONE=0
while IFS= read -r task || [ -n "$task" ]; do
  task="${task%%#*}"
  task="$(printf '%s' "$task" | xargs)"
  [ -n "$task" ] || continue
  if [ -d "$HARNESS/artifacts/$task" ] && python3 - "$HARNESS/artifacts/manifest.json" "$task" <<'PY'
import json,sys
try: d=json.load(open(sys.argv[1]))
except Exception: sys.exit(1)
sys.exit(0 if sys.argv[2] in (d.get('tasks') or {}) else 1)
PY
  then
    echo "== skip $task (already in Neon artifacts)"
    DONE=$((DONE+1))
    continue
  fi
  log="$LOG_DIR/neon-${task}.log"
  echo "== $(date -u +%FT%TZ) starting $task (log $log)"
  before_runs=$(ls -dt "$ROOT"/ple/runs/* 2>/dev/null | head -1 || true)
  rc=0
  ( cd "$ROOT/ple" && timeout 22200 uv run python eval/run.py "$HARNESS" --tasks "$task" --env-file "$ENV_FILE" ) >"$log" 2>&1 || rc=$?
  run_dir=$(ls -dt "$ROOT"/ple/runs/* 2>/dev/null | head -1 || true)
  stats=$(python3 - "$run_dir" "$task" <<'PY'
import json,sys,pathlib
run,task=sys.argv[1],sys.argv[2]
p=pathlib.Path(run)/'results.json'
if not p.is_file(): print('NA NA NA NA NA'); raise SystemExit
d=json.loads(p.read_text())
row=next((x for x in d.get('tasks',[]) if x.get('id')==task),None)
if not row: print('NA NA NA NA NA'); raise SystemExit
tok=row.get('tokens') or {}
inp=int(tok.get('input',0)); cache=int(tok.get('cache',0)); out=int(tok.get('output',0))
cost=(inp-cache)*3.0/1e6 + cache*0.15/1e6 + out*15.0/1e6
print(f"{row.get('status','?')} {row.get('score','?')} {row.get('measured','?')} {cost:.4f} {run}")
PY
)
  read -r status score measured cost run_dir_res <<<"$stats" || true
  if ! [ -d "$HARNESS/artifacts/$task" ]; then
    echo "!! $task produced no artifacts (rc=$rc status=${status:-?}); stopping to preserve prior artifacts."
    tail -25 "$log" || true
    exit 1
  fi
  git -C "$HARNESS" add -A -- artifacts
  if ! git -C "$HARNESS" diff --cached --quiet; then
    git -C "$HARNESS" -c user.name="PLE team" -c user.email="team@local" commit -q -m "Neon artifacts: $task (${run_dir_res:-unknown run})"
  fi
  DONE=$((DONE+1))
  if [ "${cost:-NA}" != "NA" ]; then TOTAL=$(python3 -c "print(f'{$TOTAL + ${cost:-0}:.4f}')"); fi
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$task" "${score:-NA}" "${cost:-NA}" "${TOTAL:-NA}" "${run_dir_res:-NA}" >> "$STATE"
  echo "== done $task score=${score:-NA} est_cost=\$${cost:-NA} cumulative=\$${TOTAL} rc=$rc commit=$(git -C "$HARNESS" log -1 --format=%h)"
done < "$QUEUE"
echo "== queue finished: $DONE task(s), estimated Neon cost \$${TOTAL}"
git -C "$HARNESS" log --oneline -8
