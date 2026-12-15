#!/usr/bin/env bash
# Run the dev set (or a subset) against the Bedrock proxy, detached-friendly.
#
#   scripts/run-dev.sh                          # all 29 dev tasks
#   scripts/run-dev.sh wind-diaphragm-shear     # one
#   scripts/run-dev.sh a,b,c                    # several, comma separated
#   LOG=/tmp/x.log scripts/run-dev.sh ...       # choose the log
#
# Re-execs itself through `sg docker` when the calling shell predates the docker
# group, so it works from an old terminal, a systemd unit, or an agent.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"

if ! docker info >/dev/null 2>&1; then
  if getent group docker 2>/dev/null | cut -d: -f4 | tr ',' '\n' | grep -qx "${USER:-$(id -un)}"; then
    exec sg docker -c "$(printf '%q ' "$0" "$@")"
  fi
  echo "docker is not usable: see docs/RUNBOOK.md §0" >&2
  exit 1
fi

# snap Docker cannot exec with --security-opt no-new-privileges (RUNBOOK §0)

# Harbor writes its compose files into tempfile dirs; keep them out of /tmp,
# which the confined docker CLI has been unable to open (RUNBOOK §0)
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"

# eval/run.py lives in the competition repo; `../harness` is relative to it
cd ple

# a suspended machine freezes CLOCK_MONOTONIC, so every timeout pauses too
# (D008): hold the machine awake for the duration of the run
INHIBIT=()
# only where it actually works: on EC2 there is no session for polkit and
# systemd-inhibit refuses without running the command at all
if command -v systemd-inhibit >/dev/null 2>&1 && systemd-inhibit --what=sleep:idle --mode=block --why=probe true 2>/dev/null; then
  INHIBIT=(systemd-inhibit --what=sleep:idle --mode=block --why="PLE dev run")
fi

TASKS=${1:-}
ARGS=(../harness --env-file "$HOME/ple.env")
[ -n "$TASKS" ] && ARGS+=(--tasks "$TASKS")

echo "started $(date -u +%FT%TZ)  tasks=${TASKS:-all}"
"${INHIBIT[@]}" uv run python eval/run.py "${ARGS[@]}"
rc=$?
echo "eval exited $rc at $(date -u +%FT%TZ)"
cd ..
python3 evidence/ledger.py ingest --all || true
python3 evidence/ledger.py report || true
exit $rc
