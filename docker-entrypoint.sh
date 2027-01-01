#!/bin/sh
# Orysa entrypoint: том Railway/VPS монтується root-власником, а
# застосунок працює не від root. Готуємо каталоги даних, віддаємо
# їх користувачу orysa і скидаємо привілеї перед стартом.
set -e

# Railway may run a prebuilt image without Git metadata. Use the revision
# stamped into that image by docker.yml, preserving an explicit override.
if [ -z "${APP_COMMIT_SHA:-}" ] && [ -r static/revision.txt ]; then
    revision=$(cat static/revision.txt)
    case "$revision" in
        *[!0-9a-f]*) ;;
        *) if [ "${#revision}" -eq 40 ]; then export APP_COMMIT_SHA="$revision"; fi ;;
    esac
fi

# Auto applies only to the established Orysa deployment. Explicit Railway
# settings win. New volumes need the original invite-only owner bootstrap.
case "${REGISTRATION_MODE:-}" in
    open|invite) ;;
    auto)
        REGISTRATION_MODE=invite
        if [ "${RAILWAY_PUBLIC_DOMAIN:-}" = orysa-production.up.railway.app ] &&
           [ -s "${DATABASE_PATH:-/data/social.db}" ] &&
           python3 - <<'PYTHON'
from pathlib import Path
import os
import sqlite3
import sys

path = Path(os.getenv("DATABASE_PATH") or "/data/social.db").resolve()
try:
    with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
        existing = db.execute("SELECT 1 FROM users WHERE is_assistant = 0 LIMIT 1").fetchone()
except sqlite3.Error:
    sys.exit(1)
sys.exit(0 if existing else 1)
PYTHON
        then
            REGISTRATION_MODE=open
        fi
        ;;
    *) REGISTRATION_MODE=invite ;;
esac
export REGISTRATION_MODE

server=app.py
if { [ -n "${TURN_URL:-}" ] && [ -n "${TURN_SHARED_SECRET:-}" ]; } ||
   { [ -n "${CF_TURN_KEY_ID:-}" ] && [ -n "${CF_TURN_API_TOKEN:-}" ]; }; then
    server=turn_server.py
fi

DB_DIR=$(dirname "${DATABASE_PATH:-/data/social.db}")
UPLOAD_DIR="${UPLOAD_DIR:-/data/uploads}"
mkdir -p "$DB_DIR" "$UPLOAD_DIR"

# Відео-воркер поруч у тому ж контейнері (том бачить лише цей сервіс):
# драбина якостей/HLS/постер, карантин оригіналів. Вимкнути: MEDIA_WORKER=0.
start_media_worker() {
    if [ "${MEDIA_WORKER:-1}" = "1" ]; then
        ( sleep 30
          while true; do
              python3 scripts/media_worker.py || true
              sleep 60
          done ) &
    fi
}

if [ "$(id -u)" = "0" ] && id orysa >/dev/null 2>&1; then
    for dir in "$DB_DIR" "$UPLOAD_DIR"; do
        if [ "$(stat -c %U "$dir" 2>/dev/null || echo '?')" != "orysa" ]; then
            chown -R orysa "$dir"
        fi
    done
    # Воркер теж не від root.
    if [ "${MEDIA_WORKER:-1}" = "1" ]; then
        runuser -u orysa -- sh -c 'sleep 30; while true; do python3 scripts/media_worker.py || true; sleep 60; done' &
    fi
    exec runuser -u orysa -- python3 "$server"
fi

start_media_worker
exec python3 "$server"
