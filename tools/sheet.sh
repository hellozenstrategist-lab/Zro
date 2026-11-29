#!/usr/bin/env bash
# Usage: tools/sheet.sh <pack-letter|example> [out.png]
# Renders every frame of every animation in a pack to a PNG contact sheet with headless Chrome.
set -euo pipefail
cd "$(dirname "$0")/.."
pack="$1"; out="${2:-tools/sheet-$pack.png}"
n=$(grep -c "ZRO.define(" "zro-pack-$pack.js" || true)
h=$(( 40 + n * 140 ))
# serve over file:// ; gallery loads zro-pack-<pack>.js when given ?packs=<pack>
google-chrome --headless=new --disable-gpu --no-sandbox --hide-scrollbars --virtual-time-budget=3000 \
  --window-size=2400,"$h" --screenshot="$PWD/$out" \
  "file://$PWD/zro-gallery.html?sheet=1&packs=$pack&only=$(node -e "
const s=require('fs').readFileSync('zro-pack-$pack.js','utf8');console.log([...s.matchAll(/ZRO\.define\('([a-z0-9-]+)'/g)].map(m=>m[1]).join(','))")" >/dev/null 2>&1
echo "$out ($n animations)"
