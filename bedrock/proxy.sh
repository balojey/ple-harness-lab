# Bedrock as the competition's model endpoint.
#
#   ./x proxy start     # background, logs to bedrock/proxy.log
#   ./x proxy status
#   ./x proxy stop
#   ./x proxy test      # tool-call round trip through the proxy
#
# The proxy presents the model names the kit sends, so `model_api:
# google-cloud/gpt-oss-120b` reaches Bedrock's gpt-oss-120b (the same weights the
# evaluator serves) without touching submission.yaml.
set -euo pipefail
cd "$(dirname "$0")/.."

CONF=bedrock/proxy.yaml
LOG=bedrock/proxy.log
PID=bedrock/proxy.pid
PORT=${MODEL_PROXY_PORT:-4000}

# keys live in ~/ple.env, same as ./x and the ledger
if [ -f "$HOME/ple.env" ]; then
  while IFS='=' read -r k v; do
    case "$k" in ''|\#*) continue ;; esac
    [ -z "${!k:-}" ] && export "$k=$v"
  done < "$HOME/ple.env"
fi

key() {
  [ -n "${MODEL_PROXY_KEY:-}" ] || {
    echo "MODEL_PROXY_KEY is not set and ~/ple.env has no entry for it." >&2
    echo "add one:  echo \"MODEL_PROXY_KEY=\$(openssl rand -hex 24)\" >> ~/ple.env" >&2
    exit 1
  }
}

case "${1:-status}" in
  start)
    key
    [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null && { echo "already running (pid $(cat "$PID"))"; exit 0; }
    if command -v aws >/dev/null 2>&1; then
      aws sts get-caller-identity >/dev/null 2>&1 || { echo "no working AWS credentials (aws sts get-caller-identity failed)" >&2; exit 1; }
    elif grep -qi amazon /sys/devices/virtual/dmi/id/sys_vendor 2>/dev/null; then
      :  # EC2 instance role via IMDS; boto3 picks it up
    else
      echo "aws cli missing and not on EC2 (no instance role)" >&2; exit 1
    fi
    nohup uv run --no-project --python 3.11 --with 'litellm[proxy]==1.90.0' litellm \
      --config "$CONF" --host "${MODEL_PROXY_HOST:-0.0.0.0}" --port "$PORT" \
      >"$LOG" 2>&1 &
    echo $! > "$PID"
    for _ in $(seq 1 60); do
      if curl -fsS "http://localhost:$PORT/health/liveliness" >/dev/null 2>&1; then
        echo "proxy up on :$PORT (pid $(cat "$PID"), log $LOG)"; exit 0
      fi
      sleep 1
    done
    echo "proxy did not come up in 60s; last lines of $LOG:" >&2
    tail -20 "$LOG" >&2
    exit 1
    ;;
  stop)
    if [ -f "$PID" ]; then kill "$(cat "$PID")" 2>/dev/null || true; rm -f "$PID"; echo "stopped"; else echo "not running"; fi
    ;;
  status)
    if [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null; then
      echo "running (pid $(cat "$PID")) on :$PORT"
      curl -fsS "http://localhost:$PORT/v1/models" -H "Authorization: Bearer ${MODEL_PROXY_KEY:-x}" 2>/dev/null | head -c 400 || true
      echo
    else
      echo "not running"
    fi
    ;;
  test)
    key
    echo "== tool-call round trip through the proxy =="
    for m in gpt-oss-120b kimi-k3.1 qwen3-vl-235b; do
      out=$(curl -fsS "http://localhost:$PORT/v1/chat/completions" \
        -H "Authorization: Bearer $MODEL_PROXY_KEY" -H 'content-type: application/json' \
        -d "{\"model\":\"$m\",\"messages\":[{\"role\":\"user\",\"content\":\"Weather in Lagos? Use the tool.\"}],\"tools\":[{\"type\":\"function\",\"function\":{\"name\":\"get_weather\",\"description\":\"Weather for a city\",\"parameters\":{\"type\":\"object\",\"properties\":{\"city\":{\"type\":\"string\"}},\"required\":[\"city\"]}}}],\"max_tokens\":256}" 2>/dev/null) || { echo "  $m: request failed"; continue; }
      printf '  %-14s ' "$m"
      printf '%s' "$out" | python3 -c 'import json,sys; d=json.load(sys.stdin); c=d["choices"][0]["message"]; print("tool_calls:", [(t["function"]["name"], t["function"]["arguments"]) for t in (c.get("tool_calls") or [])] or "NONE", "| finish:", d["choices"][0].get("finish_reason"))' 2>/dev/null || echo "unparseable: ${out:0:200}"
    done
    ;;
  *) echo "usage: $0 {start|stop|status|test}" >&2; exit 2 ;;
esac
