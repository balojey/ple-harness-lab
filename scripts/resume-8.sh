#!/usr/bin/env bash
# One command after any reboot or power-off: clean up, start the proxy, resume the
# 8-task baseline. Already-measured tasks are skipped; the rest are retried.
#
#   scripts/resume-8.sh
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"

echo "== cleaning dead containers"
sg docker -c "docker ps -aq --filter name=plebench --filter name=wind-diaphragm --filter name=roof-deck --filter name=foundation-strategy --filter name=data-center-site --filter name=lv-cable --filter name=solar-supplemental --filter name=heat-rejection --filter name=les-mesh | xargs -r docker rm -f" >/dev/null 2>&1 || true

echo "== starting proxy"
./x proxy start | tail -1
./x proxy test 2>&1 | tail -1

TASKS="wind-diaphragm-shear,roof-deck-design,foundation-strategy,data-center-site-model,lv-cable-sizing,solar-supplemental-review,heat-rejection-life-cycle-cost,les-mesh-resolution"
LOG="runs-logs/run8-$(date -u +%Y%m%d-%H%M%S).log"
echo "== resuming 8-task baseline; log: $LOG"
exec scripts/run-tasks-resumable.sh kimi-k3.1 "$TASKS" 2>&1 | tee "$LOG"
