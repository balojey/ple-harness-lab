#!/usr/bin/env bash
# Pre-build dev-task images with the tag the kit looks for, without its 60-min cap.
#
# `eval/run.py` refuses to wait more than an hour for a task image, and these
# images install FreeCAD + GDAL + LibreOffice + PostgreSQL + MySQL + a dozen
# Python MCP services. Building them here (no timeout) means the kit's
# `task_image()` finds the tag with `docker image inspect` and skips the build.
#
#   scripts/prebuild-task-images.sh wind-diaphragm-shear,solar-witness-test-package
#
# The tag hashes the task's `environment/` folder exactly as kit/eval does:
#   plebench-task-<task>:<sha256 of the sorted "<file-sha>  <relpath>" listing>[:20]
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"

if ! docker info >/dev/null 2>&1; then
  getent group docker 2>/dev/null | cut -d: -f4 | tr ',' '\n' | grep -qx "${USER:-$(id -un)}" \
    && exec sg docker -c "$(printf '%q ' "$0" "$@")"
  echo "docker is not usable: docs/RUNBOOK.md §0" >&2
  exit 1
fi

TASKS=${1:?usage: prebuild-task-images.sh <task-id[,task-id...]>}
TASKS_REV=$(ls -dt "$HOME"/plebench-cache/tasks/*/tasks "$HOME"/.cache/plebench/tasks/*/tasks 2>/dev/null | head -1 || true)
[ -n "$TASKS_REV" ] || { echo "no downloaded dev tasks; run eval/run.py once" >&2; exit 1; }

IFS=',' read -ra LIST <<< "$TASKS"
for t in "${LIST[@]}"; do
  env="$TASKS_REV/$t/environment"
  [ -f "$env/Dockerfile" ] || { echo "skip $t: no environment/Dockerfile" >&2; continue; }
  tag=$(python3 - "$env" "$t" <<'PY'
import hashlib, pathlib, sys
env, task = pathlib.Path(sys.argv[1]), sys.argv[2]
rows = []
for p in env.rglob("*"):
    if p.is_symlink() or not p.is_file():
        continue
    rel = p.relative_to(env).as_posix()
    if "__pycache__" in rel.split("/"):
        continue
    rows.append((rel, hashlib.sha256(p.read_bytes()).hexdigest()))
listing = "".join(f"{sha}  {rel}\n" for rel, sha in sorted(rows))
print(f"plebench-task-{task}:{hashlib.sha256(listing.encode()).hexdigest()[:20]}")
PY
)
  if docker image inspect "$tag" >/dev/null 2>&1; then
    echo "already built: $tag"
    continue
  fi
  # This machine has no IPv6 route but Fastly hosts (pypi, files.pythonhosted)
  # resolve to IPv6 first, so package downloads intermittently time out. Layer
  # caching makes a retry cheap: only the failed RUN re-executes.
  for attempt in 1 2 3 4 5; do
    echo "=== building $t -> $tag  attempt $attempt  ($(date -u +%FT%TZ)) ==="
    if docker build -t "$tag" "$env"; then
      echo "=== built $t  ($(date -u +%FT%TZ)) ==="
      break
    fi
    if [ "$attempt" = 5 ]; then echo "=== $t failed 5 attempts, giving up ==="; exit 1; fi
    echo "--- attempt $attempt failed (network?); retrying in 30s ---"
    sleep 30
  done
done
