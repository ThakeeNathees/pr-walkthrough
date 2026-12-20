#!/usr/bin/env bash
# Cloudflare Pages: one preview branch per PR -> https://pr-<n>.<project>.pages.dev
# Needs: CLOUDFLARE_API_TOKEN (scope: Cloudflare Pages Edit), CLOUDFLARE_ACCOUNT_ID,
#        option `project` (PRW_OPT_PROJECT). Make it private with Cloudflare Access.
set -euo pipefail
skip() { echo "cloudflare: $*"; exit 3; }
[[ -n "${CLOUDFLARE_API_TOKEN:-}" ]] || skip "CLOUDFLARE_API_TOKEN is not set"
[[ -n "${CLOUDFLARE_ACCOUNT_ID:-}" ]] || skip "CLOUDFLARE_ACCOUNT_ID is not set"
PROJECT="${PRW_OPT_PROJECT:-${PRW_CF_PROJECT:-}}"
[[ -n "$PROJECT" ]] || skip "option \`project\` is not set"
if command -v wrangler >/dev/null; then WR=(wrangler); else WR=(npx --yes wrangler@4); fi
OUT="$("${WR[@]}" pages deploy "$PRW_DIST" --project-name "$PROJECT" --branch "$PRW_SLUG" --commit-dirty=true 2>&1)" \
  || { echo "$OUT"; exit 1; }
echo "$OUT"
# the stable branch alias, not the per-deploy hash URL
ALIAS="$(grep -Eo "https://${PRW_SLUG}\.[a-z0-9.-]+\.pages\.dev" <<<"$OUT" | tail -1 || true)"
[[ -n "$ALIAS" ]] && echo "$ALIAS"
