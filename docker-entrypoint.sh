#!/bin/sh
# Orysa entrypoint: том Railway/VPS монтується root-власником, а
# застосунок працює не від root. Готуємо каталоги даних, віддаємо
# їх користувачу orysa і скидаємо привілеї перед стартом.
set -e

DB_DIR=$(dirname "${DATABASE_PATH:-/data/social.db}")
UPLOAD_DIR="${UPLOAD_DIR:-/data/uploads}"
BACKUP_DIR="${BACKUP_DIR:-$DB_DIR/backups}"
mkdir -p "$DB_DIR" "$UPLOAD_DIR" "$BACKUP_DIR"
export BACKUP_DIR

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
    # Щоденний бекап бази+медіа на той самий том (ротація BACKUP_KEEP,
    # типово 14). Вимкнути: BACKUP_LOOP=0. Копії поза сервер щотижня —
    # вручну за BETA.md: бекап на тому ж томі не рятує від втрати тому.
    if [ "${BACKUP_LOOP:-1}" = "1" ]; then
        runuser -u orysa -- sh -c 'sleep 3600; while true; do python3 scripts/backup.py backup --out "$BACKUP_DIR" || true; sleep 86400; done' &
    fi
    exec runuser -u orysa -- python3 app.py
fi

start_media_worker
if [ "${BACKUP_LOOP:-1}" = "1" ]; then
    ( sleep 3600
      while true; do
          python3 scripts/backup.py backup --out "$BACKUP_DIR" || true
          sleep 86400
      done ) &
fi
exec python3 app.py
