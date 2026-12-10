#!/usr/bin/env bash
# Workspace control: one interface, no make required.
#
#   ./x            list commands
#   ./x status     rubric readiness + the single next action
set -euo pipefail
cd "$(dirname "$0")"

# uv installs to ~/.local/bin, which is not on PATH in a fresh shell
PATH="$HOME/.local/bin:$PATH"
export PATH

# Docker group membership only applies to sessions started after `usermod`, so a
# terminal opened before the fix (and any agent process spawned from it) still
# gets "permission denied". Re-exec through `sg`, which re-reads the group file.
if [ -z "${PLE_X_SG:-}" ] && ! docker info >/dev/null 2>&1; then
  if getent group docker 2>/dev/null | cut -d: -f4 | tr ',' '\n' | grep -qx "${USER:-$(id -un)}"; then
    export PLE_X_SG=1
    exec sg docker -c "$(printf '%q ' "$0" "$@")"
  fi
fi

PY=${PY:-python3}
PLE=ple
ENTRY=harness
LEDGER="$PY evidence/ledger.py"

# snap Docker cannot exec containers with --security-opt no-new-privileges;
# scripts/kit-local-patch.sh makes the kit honour this switch. See RUNBOOK §0.
export PLE_DROP_NNP=1

ENVF=${PLE_ENV:-$HOME/ple.env}
ENVF_ARG=()
[ -f "$ENVF" ] && ENVF_ARG=(--env-file "$ENVF")

die() { printf '%s\n' "$*" >&2; exit 2; }

need() {
  command -v "$1" >/dev/null 2>&1 || die "missing: $1 — see docs/RUNBOOK.md §0"
}

need_docker() {
  need docker
  docker info >/dev/null 2>&1 || die "Docker is installed but not usable (usually the socket group):
  sudo groupadd docker && sudo usermod -aG docker \"$USER\" && sudo snap restart docker
  then a NEW shell: id -nG | grep -qw docker
  see docs/RUNBOOK.md §0"
}

usage() {
  cat <<'EOF'
PLE harness workspace

  ./x status              rubric readiness + the single next action
  ./x check               kit check: build + smoke-test the entry (needs Docker)
  ./x validate            submission.yaml only (no Docker, no model)
  ./x build               build the entry bundle + serve image (no model, no key)
  ./x task <task-id>      run one dev task
  ./x dev                 run all 29 dev tasks, export artifacts/ (hours), ingest
  ./x regrade <run-dir>   re-grade a finished run without re-running the harness
  ./x ingest              ledger every run in ple/runs/
  ./x baseline            import the template's committed artifacts as tpl-baseline
  ./x figures             regenerate docs/writeup/figures/*
  ./x label <task> <run> <label> [--note "..."]
  ./x tag <run> <tag>     name an experiment
  ./x trace <task> <run>  where that task's trajectory and final message live
  ./x hf                  can the token actually read the gated dev-set files?
  ./x proxy start|stop|status|test   the Bedrock model proxy (see bedrock/proxy.yaml)
  ./x wc                  writeup word count against the 2,000 cap

Keys are read from ~/ple.env (override with PLE_ENV=<file>); never from the repo.

Task ids: grep '^- id:' ple/eval/dev_set.yaml
EOF
}

case "${1:-}" in
  ""|-h|--help|help) usage ;;

  status)   $LEDGER status ;;
  baseline) $LEDGER baseline ;;
  ingest)   $LEDGER ingest --all ;;
  figures|report) $LEDGER report ;;
  label)    shift; $LEDGER label "$@" ;;
  tag)      shift; $LEDGER tag "$@" ;;
  note)     shift; $LEDGER note "$@" ;;
  trace)    shift; $LEDGER trace "$@" ;;
  proxy)    shift; bedrock/proxy.sh "$@" ;;
  hf)       ( cd "$PLE" && uv run python ../scripts/hf-check.py ) ;;

  wc)
    $PY - <<'EOF'
import pathlib, re
t = pathlib.Path("docs/writeup/WRITEUP.md").read_text()
t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
t = re.sub(r"^#.*$", " ", t, flags=re.M)
n = len(t.split())
print(f"{n} words / 2000 ({'ok' if n <= 2000 else 'OVER'})")
EOF
    ;;

  validate)
    need uv
    ( cd "$PLE" && uv run python -m kit validate "../$ENTRY" ) ;;

  build)
    need uv; need_docker
    ( cd "$PLE" && uv run python -m kit build "../$ENTRY" ) ;;

  check)
    need uv; need_docker
    ( cd "$PLE" && uv run python -m kit check "../$ENTRY" "${ENVF_ARG[@]}" ) ;;

  task)
    [ $# -ge 2 ] || die "usage: ./x task <task-id>"
    need uv; need_docker
    ( cd "$PLE" && uv run python eval/run.py "../$ENTRY" --tasks "$2" "${ENVF_ARG[@]}" )
    $LEDGER ingest --all ;;

  dev)
    need uv; need_docker
    echo "full dev set: 29 tasks, up to 6 h each. Commit the harness first."
    ( cd "$PLE" && uv run python eval/run.py "../$ENTRY" "${ENVF_ARG[@]}" )
    $LEDGER ingest --all
    $LEDGER report ;;

  regrade)
    [ $# -ge 2 ] || die "usage: ./x regrade ple/runs/<run-id>"
    need uv; need_docker
    ( cd "$PLE" && uv run python eval/run.py --regrade "$2" "${ENVF_ARG[@]}" )
    $LEDGER ingest --all ;;

  *) die "unknown command: $1 (try ./x)" ;;
esac
