#!/bin/sh
set -eu

api_pid=""
web_pid=""

cleanup() {
  if [ -n "$web_pid" ]; then
    kill "$web_pid" 2>/dev/null || true
  fi
  if [ -n "$api_pid" ]; then
    kill "$api_pid" 2>/dev/null || true
  fi
}

trap 'cleanup; exit 0' INT TERM

/app/.venv/bin/python -m uvicorn main:app --app-dir /app/backend --host 127.0.0.1 --port 8001 &
api_pid=$!

ready=0
i=0
while [ "$i" -lt 40 ]; do
  if /app/.venv/bin/python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/api/health', timeout=2)" >/dev/null 2>&1; then
    ready=1
    break
  fi
  i=$((i + 1))
  sleep 1
done

if [ "$ready" -ne 1 ]; then
  echo "API did not become healthy" >&2
  cleanup
  exit 1
fi

if [ ! -f /app/frontend/server.js ]; then
  echo "Next standalone server.js is missing" >&2
  find /app/frontend -name server.js >&2 || true
  cleanup
  exit 1
fi

HOSTNAME=0.0.0.0 PORT="${PORT:-8080}" node /app/frontend/server.js &
web_pid=$!

while kill -0 "$api_pid" 2>/dev/null && kill -0 "$web_pid" 2>/dev/null; do
  sleep 2
done

cleanup
exit 1
