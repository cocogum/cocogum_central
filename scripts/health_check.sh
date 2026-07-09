#!/usr/bin/env bash
set -euo pipefail

APP_URL="${APP_URL:-http://localhost:8000}" 
FAIL=0

check() {
  local path="$1"; shift
  if curl -fsS -m 5 "$APP_URL$path" >/dev/null; then
    echo "[OK] $path"
  else
    echo "[FAIL] $path" >&2
    FAIL=1
  fi
}

check "/"
check "/admin/login/"

if [ "$FAIL" -eq 0 ]; then
  echo "All health checks passed"
else
  echo "Some checks failed" >&2
  exit 1
fi
