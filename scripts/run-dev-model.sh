#!/usr/bin/env bash
# Run dev tasks on a Bedrock model that is NOT a google-cloud id.
#
# `submission.yaml` must stay a google-cloud entry (that is what gets submitted),
# so a dev run on e.g. kimi-k3.1 uses a throwaway copy of the entry with
# `model_api: openai-compatible/<model>`, pointed at the local proxy with
# --model-base-url. The copy lives in .bench/ and is never committed.
#
#   scripts/run-dev-model.sh kimi-k3.1 wind-diaphragm-shear,foundation-strategy
#
# Requires MODEL_API_KEY (the proxy key) in ~/ple.env or the environment.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"

if ! docker info >/dev/null 2>&1; then
  getent group docker 2>/dev/null | cut -d: -f4 | tr ',' '\n' | grep -qx "${USER:-$(id -un)}" \
    && exec sg docker -c "$(printf '%q ' "$0" "$@")"
  echo "docker is not usable: docs/RUNBOOK.md §0" >&2
  exit 1
fi

# a suspended machine freezes CLOCK_MONOTONIC, so every timeout pauses too (D008)
INHIBIT=()
# only where it actually works: on EC2 there is no session for polkit and
# systemd-inhibit refuses without running the command at all
if command -v systemd-inhibit >/dev/null 2>&1 && systemd-inhibit --what=sleep:idle --mode=block --why=probe true 2>/dev/null; then
  INHIBIT=(systemd-inhibit --what=sleep:idle --mode=block --why="PLE dev run")
fi

MODEL=${1:?usage: run-dev-model.sh <model> <task-id[,task-id...]>}
TASKS=${2:?usage: run-dev-model.sh <model> <task-id[,task-id...]>}
SLUG=$(printf '%s' "$MODEL" | tr -c 'a-z0-9' '-' | sed 's/^-*//; s/-*$//')
ENTRY="${PLE_BENCH_DIR:-$HOME/ple-bench}/$SLUG"
PROXY=${MODEL_PROXY_URL:-http://localhost:4000}

mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"

# a lean copy: harness code only, no artifacts, no .git
rm -rf "$ENTRY"
mkdir -p "$ENTRY"
for f in serve.py harness.py taskbridge.py task-tools.ts package.json package-lock.json \
         requirements.txt LICENSE; do
  [ -f "harness/$f" ] && cp "harness/$f" "$ENTRY/"
done
# vendored deps: copy so the builder skips npm ci
[ -d harness/node_modules ] && cp -r harness/node_modules "$ENTRY/"
{ sed -e "s/^name: .*/name: alexandria-$SLUG/" \
      -e "s|^model_api: .*|model_api: openai-compatible/$MODEL|" \
      harness/submission.yaml
  # placeholder required by the schema; the real URL comes from --model-base-url
  echo "model_base_url: https://llm.example.org/v1"
} > "$ENTRY/submission.yaml"
# this network drops long reads: give npm a longer leash in the throwaway entry
sed -i 's|npm ci --prefix {src} --no-fund --no-audit|npm ci --prefix {src} --no-fund --no-audit --fetch-retries=5 --fetch-retry-mintimeout=20000 --fetch-retry-maxtimeout=120000 --fetch-timeout=600000|' "$ENTRY/submission.yaml"

echo "=== dev entry: $ENTRY (model openai-compatible/$MODEL via $PROXY) ==="
cd ple
"${INHIBIT[@]}" uv run python eval/run.py "$ENTRY" --tasks "$TASKS" \
  --model-base-url "$PROXY/v1" --env-file "$HOME/ple.env"
rc=$?
echo "eval exited $rc at $(date -u +%FT%TZ)"
cd ..
python3 evidence/ledger.py ingest --all || true
python3 evidence/ledger.py report || true
exit $rc
