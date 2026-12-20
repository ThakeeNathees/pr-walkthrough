#!/usr/bin/env bash
# Builds the live demo (a walkthrough of vitejs/vite#20916) from template.html and the
# data in this folder. Usage: demo/build.sh <output folder>
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="${1:?usage: demo/build.sh <output folder>}"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/dist"
cp "$here/tour.json" "$here/diff.json" "$work/"
cp -r "$here/audio" "$work/dist/"
export PRW_WORK_DIR="$work"
python3 "$here/../scripts/validate.py"
python3 "$here/../scripts/build.py"
rm -f "$work/dist/_headers"   # the demo is public; the noindex headers are for private walkthroughs
cp "$here/NOTICE.txt" "$work/dist/"
mkdir -p "$out"
cp -r "$work/dist/." "$out/"
echo "demo built in $out"
