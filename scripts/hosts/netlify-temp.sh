#!/usr/bin/env bash
# Netlify anonymous deploy: no account and no setup, but PUBLIC and deleted after about
# an hour unless claimed. For trying the skill out. Needs allow_public.
set -euo pipefail
if command -v netlify >/dev/null; then NL=(netlify); else NL=(npx --yes netlify-cli); fi
"${NL[@]}" deploy --dir="$PRW_DIST" --no-build --allow-anonymous --json 2>&1
echo "netlify-temp: this page is public and is deleted after about an hour unless claimed."
