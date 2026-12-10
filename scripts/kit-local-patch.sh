#!/usr/bin/env bash
# Local-only patch: snap Docker cannot honour --security-opt no-new-privileges.
#
# Symptom: every container the kit starts dies with
#   exec /usr/local/bin/python3: operation not permitted
# Isolated on 2026-12-10 (Ubuntu 21.04 + docker snap 29.10.0): the flag alone is
# enough to break exec, with or without apparmor=unconfined / seccomp=unconfined.
#
# The patch makes kit/stack.py omit the flag unless PLE_KEEP_NNP=1 (default:
# omitted). The evaluator still applies the flag, so nothing we test depends on
# its absence. Reverting is `git -C ple checkout kit/stack.py`.
#
#   scripts/kit-local-patch.sh          # apply (idempotent)
#   scripts/kit-local-patch.sh --check  # exit 1 if not applied
set -euo pipefail
cd "$(dirname "$0")/.."
FILE=ple/kit/stack.py
MARK=PLE_KEEP_NNP

applied() { grep -q "$MARK" "$FILE"; }

if [ "${1:-}" = "--check" ]; then
  applied && echo "applied" || { echo "not applied"; exit 1; }
  exit 0
fi

if applied; then
  echo "already applied"
  exit 0
fi

python3 - "$FILE" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
s = p.read_text()
old = '        "--security-opt",\n        "no-new-privileges",\n'
new = ('        # local-only: snap Docker cannot exec with this flag (see scripts/kit-local-patch.sh)\n'
       '        *(["--security-opt", "no-new-privileges"] if __import__("os").environ.get("PLE_KEEP_NNP") else []),\n')
n = s.count(old)
if n != 2:
    sys.exit(f"expected 2 occurrences of the flag pair, found {n}; upstream changed, re-check the patch")
p.write_text(s.replace(old, new))
print(f"patched {n} call sites in {p}")
PY
echo "the flag is now omitted by default (PLE_KEEP_NNP=1 restores it)"
