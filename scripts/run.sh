#!/usr/bin/env bash
# Validate the tour, render narration, build the page, publish it, update the PR comment.
#
#   run.sh --pr <number> [--repo owner/name] [--dry-run] [--no-audio] [--no-publish]
#
# Run diff.py and write tour.json in the work folder (workdir.py prints it) first. Optional parts (audio,
# publishing) are skipped with a message when not configured.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PR="" REPO="" DRY=0 AUDIO=1 PUBLISH=1
while [[ $# -gt 0 ]]; do
  case "$1" in
    --pr) PR="$2"; shift 2 ;;
    --repo) REPO="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    --no-audio) AUDIO=0; shift ;;
    --no-publish) PUBLISH=0; shift ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
done
[[ -n "$PR" ]] || { echo "usage: run.sh --pr <number> [--repo owner/name] [--dry-run] [--no-audio] [--no-publish]" >&2; exit 2; }
WORK="$(python3 "$HERE/workdir.py")"

echo "== validate"; python3 "$HERE/validate.py"
echo "== audio"
if [[ $AUDIO == 1 ]]; then python3 "$HERE/tts.py"; else rm -rf "$WORK/dist/audio"; echo "skipped (--no-audio)"; fi
echo "== build"; python3 "$HERE/build.py"
echo "== publish"
if [[ $PUBLISH == 1 && $DRY == 0 ]]; then python3 "$HERE/publish.py" --pr "$PR"; else rm -f "$WORK/url.txt" "$WORK/url_kind.txt"; echo "skipped"; fi
echo "== comment"
ARGS=(--pr "$PR"); [[ -n "$REPO" ]] && ARGS+=(--repo "$REPO"); [[ $DRY == 1 ]] && ARGS+=(--dry-run)
python3 "$HERE/comment.py" "${ARGS[@]}"
echo "== done. Page: $WORK/dist/index.html$( [[ -f $WORK/url.txt ]] && echo " · $(cat "$WORK/url.txt")")"
