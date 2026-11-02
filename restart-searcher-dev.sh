#!/usr/bin/env bash
# Restart the local 1action-searcher dev server (wrangler dev --remote).
# Kills only processes holding PORT (default 18877) or matching this worker's
# wrangler dev invocation, then starts a fresh detached server and health-checks it.
set -u

PORT="${PORT:-18877}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKER_DIR="$ROOT/1action-searcher"
LOG="/tmp/searcher-dev-18877.log"

kill_holder() {
  # 1) wrangler parent(s) for this exact worker+port
  pkill -f "wrangler dev.*--port[ =]$PORT" 2>/dev/null || true
  sleep 2
  # 2) anything still holding the TCP port (orphaned workerd)
  if command -v fuser >/dev/null 2>&1; then
    fuser -k "${PORT}/tcp" 2>/dev/null || true
    sleep 2
  fi
  # 3) fallback: parse ss output for remaining holders
  local pids
  pids="$(ss -ltnp 2>/dev/null | grep -oP "127\.0\.0\.1:$PORT.*users:\(\(\"\K[^\"]+(?=\",pid=\d+)" || true)"
  if [ -n "${pids:-}" ]; then
    echo "leftover holders: $pids" >&2
  fi
  if ss -ltn 2>/dev/null | grep -q "127.0.0.1:$PORT"; then
    echo "ERROR: port $PORT still held after kill; refusing to start" >&2
    return 1
  fi
  return 0
}

start_server() {
  cd "$WORKER_DIR" || { echo "ERROR: missing $WORKER_DIR" >&2; return 1; }
  : > "$LOG"
  setsid -f bun x wrangler dev --remote --port "$PORT" </dev/null >>"$LOG" 2>&1
  local attempt=0 code="000"
  while [ "$attempt" -lt 30 ]; do
    code="$(curl -sm 3 -o /dev/null -w '%{http_code}' -X POST "http://127.0.0.1:$PORT/internal/results" -H 'content-type: application/json' -d '{}' 2>/dev/null || true)"
    if [ "$code" != "000" ]; then
      echo "server up on $PORT (HTTP $code), log: $LOG"
      return 0
    fi
    attempt=$((attempt + 1))
    sleep 2
  done
  echo "ERROR: server did not respond on $PORT after 60s; log tail:" >&2
  tail -n 30 "$LOG" >&2
  return 1
}

case "${1:-restart}" in
  kill) kill_holder ;;
  start) start_server ;;
  restart) kill_holder && start_server ;;
  *) echo "usage: $0 [restart|kill|start]  (env PORT=...)" >&2; exit 2 ;;
esac
