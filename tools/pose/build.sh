#!/bin/sh
set -eu
archive=$(realpath "$1")
cd "$(dirname "$0")"
echo "28b9a96dde847d2c5dd0d44ddd131d6dfd388b8a014a4535dc31b4059ce61765  $archive" | sha256sum -c -
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
tar -xzf "$archive" -C "$tmp" model.json group1-shard1of2.bin group1-shard2of2.bin
sed 's/group1-shard/movenet-v4-shard/g' "$tmp/model.json" > ../../static/movenet-v4.json
for i in 1 2; do
  base64 "$tmp/group1-shard${i}of2.bin" > "../../assets-b64/static/movenet-v4-shard${i}of2.bin.b64"
done
cp node_modules/@tensorflow/tfjs-backend-wasm/dist/tfjs-backend-wasm*.wasm ../../static/
chmod 644 ../../static/tfjs-backend-wasm*.wasm
node_modules/.bin/esbuild worker.js --bundle --minify --supported:template-literal=false --legal-comments=inline --outfile=../../static/pose-worker.js
sed -i 's/[[:blank:]]*$//' ../../static/pose-worker.js
