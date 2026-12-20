#!/usr/bin/env bash
# Template for your own host. Copy to hosts/<name>.sh and set "host": "<name>".
#
# You get:  PRW_DIST   folder to publish (index.html + audio/)
#           PRW_SLUG   pr-<number>, a good folder or branch name
#           PRW_PR     the PR number
#           PRW_OPT_*  everything under "options" in the config (upper-cased)
# You do:   upload PRW_DIST, then print the page URL as the LAST https URL you output.
# Exit 3 when something is not configured (the run continues without a link);
# any other non-zero exit is a failure.
set -euo pipefail
skip() { echo "myhost: $*"; exit 3; }
[[ -n "${PRW_OPT_BASE_URL:-}" ]] || skip "option \`base_url\` is not set"
# upload "$PRW_DIST" to somewhere/"$PRW_SLUG"/ here
echo "${PRW_OPT_BASE_URL%/}/${PRW_SLUG}/"
