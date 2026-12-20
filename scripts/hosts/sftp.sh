#!/usr/bin/env bash
# Any server you can SSH into (Hostinger, a VPS, ...): copies the page to <target>/<pr-slug>/.
# Options: target   user@host:/path/to/public_html/walkthroughs   (required)
#          base_url https://walkthroughs.example.com               (required; the URL of target)
#          port     SSH port (default 22; Hostinger often uses 65002)
# Auth: your SSH key (agent or ~/.ssh). Protect the folder (e.g. .htaccess basic auth) and set private.
set -euo pipefail
skip() { echo "sftp: $*"; exit 3; }
T="${PRW_OPT_TARGET:-}"; B="${PRW_OPT_BASE_URL:-}"; PORT="${PRW_OPT_PORT:-22}"
[[ -n "$T" ]] || skip "option \`target\` is not set (user@host:/path)"
[[ -n "$B" ]] || skip "option \`base_url\` is not set"
DEST="${T%/}/${PRW_SLUG}"
if [[ "$T" == *:* ]]; then
  HOSTPART="${T%%:*}"; PATHPART="${T#*:}"
  ssh -p "$PORT" -o BatchMode=yes "$HOSTPART" "mkdir -p '${PATHPART%/}/${PRW_SLUG}'"
else
  mkdir -p "$DEST"   # a local path (mounted share, or for testing)
fi
if command -v rsync >/dev/null; then
  rsync -az --delete -e "ssh -p $PORT -o BatchMode=yes" "$PRW_DIST/" "$DEST/"
elif [[ "$T" == *:* ]]; then
  scp -P "$PORT" -o BatchMode=yes -r "$PRW_DIST/." "$DEST/"
else
  cp -R "$PRW_DIST/." "$DEST/"
fi
echo "${B%/}/${PRW_SLUG}/"
