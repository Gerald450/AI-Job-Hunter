#!/bin/zsh
# Ingest listings, enrich descriptions, re-check open links, then notify.
# Used by the macOS login agent com.aijobhunter.refresh (7:15am and 7:15pm).

set -euo pipefail

ROOT="/Users/geraldshimo/Desktop/AI-JOB_HUNTER/AI-Job-Hunter"
APP_DIR="${ROOT}/Backend/app"
PYTHON="${ROOT}/Backend/.venv/bin/python"
LOCK_DIR="${HOME}/Library/Logs/ai-job-hunter/refresh.lock"
LOG_DIR="${HOME}/Library/Logs/ai-job-hunter"

mkdir -p "${LOG_DIR}"

if [[ -d "${LOCK_DIR}" ]]; then
  old_pid="$(cat "${LOCK_DIR}/pid" 2>/dev/null || true)"
  if [[ -n "${old_pid}" ]] && kill -0 "${old_pid}" 2>/dev/null; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') refresh already running (pid ${old_pid}), skipped"
    exit 0
  fi
  rm -rf "${LOCK_DIR}"
fi

mkdir "${LOCK_DIR}"
echo $$ > "${LOCK_DIR}/pid"
trap 'rm -rf "${LOCK_DIR}"' EXIT

cd "${APP_DIR}"
echo "$(date '+%Y-%m-%d %H:%M:%S') starting ingest, enrich, closed check, then queue digest"
exec "${PYTHON}" main.py --enrich --close-check --digest
