#!/usr/bin/env bash
# Attach the walkthrough to the PR as a zip (one HTML file, audio inside). No hosting at all:
# reviewers download it, unzip, and open the HTML. Only people with repo access can download
# it in a private repo.
# GitHub has no public API for attachments; this uses the `gh image` extension
# (gh extension install drogers0/gh-image), which reuses your browser session. It is
# unofficial and can break if GitHub changes its upload flow.
set -euo pipefail
skip() { echo "attach: $*"; exit 3; }
[[ -f "${PRW_ZIP:-}" ]] || skip "zip not found"
gh image --help >/dev/null 2>&1 || skip "the gh-image extension is not installed (gh extension install drogers0/gh-image). Zip ready to drag into the PR by hand: $PRW_ZIP"
cd "$PRW_REPO_ROOT"
OUT="$(gh image "$PRW_ZIP" 2>&1)" || { echo "$OUT"; skip "upload failed. Zip ready to drag into the PR by hand: $PRW_ZIP"; }
echo "$OUT"
URL="$(grep -Eo 'https://github\.com/user-attachments/[^ )"]+' <<<"$OUT" | tail -1 || true)"
[[ -n "$URL" ]] || skip "no attachment URL in the output. Zip: $PRW_ZIP"
echo "$URL"
