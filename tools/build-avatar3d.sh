#!/bin/sh
# Перезбірка бандла аватара: tools/avatar3d-entry.js -> static/avatar3d.js
# Потрібні three+esbuild (npm i three esbuild у будь-якій папці, NODE_PATH
# або запуск із неї). Бандл — IIFE OrysaAvatar3D, мініфікований.
set -eu
cd "$(dirname "$0")/.."
ESBUILD="${ESBUILD:-npx -y esbuild}"
$ESBUILD tools/avatar3d-entry.js --bundle --minify --format=iife \
  --global-name=OrysaAvatar3D --outfile=static/avatar3d.js
ls -la static/avatar3d.js
