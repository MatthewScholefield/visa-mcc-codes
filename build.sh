#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
WEB_DIR="$ROOT/web"
PUBLIC_DIR="$WEB_DIR/public"

echo "Copying existing output.json to web/public..."
mkdir -p "$PUBLIC_DIR"
cp "$ROOT/output.json" "$PUBLIC_DIR/mcc-codes.json"

gzip -c "$PUBLIC_DIR/mcc-codes.json" > "$PUBLIC_DIR/mcc-codes.json.gz"

echo "Installing web dependencies..."
cd "$WEB_DIR"
npm install

echo "Building web app..."
npm run build

echo "Done. Static site in $WEB_DIR/dist/"
