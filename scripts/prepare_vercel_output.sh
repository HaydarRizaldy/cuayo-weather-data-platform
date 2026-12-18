#!/usr/bin/env bash
# Package the built Evidence site (dashboard/build) as a Vercel Build Output API v3
# directory, so `vercel deploy --prebuilt` uploads it as-is: no build runs on Vercel.
# Page routes like /accuracy are served from accuracy/index.html (deploy/vercel/config.json).
set -euo pipefail
src="${1:-dashboard/build}"
out=".vercel/output"
test -f "$src/index.html" || { echo "no built site in $src" >&2; exit 1; }
rm -rf "$out"
mkdir -p "$out/static"
cp -R "$src/." "$out/static/"
cp deploy/vercel/config.json "$out/config.json"
echo "Vercel output ready: $(find "$out/static" -type f | wc -l | tr -d ' ') files"
