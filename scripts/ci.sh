#!/bin/sh
# Orysa CI-гейт: юніт-тести, потім E2E у реальному браузері (якщо є Chrome).
set -e
cd "$(dirname "$0")/.."
# Іконки й GLB лежать у репозиторії як base64; тести потребують декодованих файлів.
python3 scripts/decode_assets.py
python3 -m unittest discover -s tests
if [ -n "$CHROME_PATH" ] || [ -x /tmp/shots/chrome-headless-shell/linux-159.0.8154.59/chrome-headless-shell-linux64/chrome-headless-shell ]; then
  node e2e/run.js
else
  echo "E2E пропущено: немає Chrome (CHROME_PATH)"
fi
