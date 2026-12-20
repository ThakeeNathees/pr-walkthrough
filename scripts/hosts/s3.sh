#!/usr/bin/env bash
# S3 (or any S3-compatible store) behind your own URL, e.g. CloudFront with a login in front.
# Options: bucket   s3://my-bucket/walkthroughs   (required)
#          base_url https://walkthroughs.example.com (required; what serves that prefix)
#          endpoint optional --endpoint-url for R2, MinIO, ...
# Auth: the normal AWS credentials (env, profile or role).
set -euo pipefail
skip() { echo "s3: $*"; exit 3; }
command -v aws >/dev/null || skip "the aws CLI is not installed"
BK="${PRW_OPT_BUCKET:-}"; B="${PRW_OPT_BASE_URL:-}"
[[ -n "$BK" ]] || skip "option \`bucket\` is not set"
[[ -n "$B" ]] || skip "option \`base_url\` is not set"
EP=(); [[ -n "${PRW_OPT_ENDPOINT:-}" ]] && EP=(--endpoint-url "$PRW_OPT_ENDPOINT")
aws "${EP[@]}" s3 sync --delete "$PRW_DIST" "${BK%/}/${PRW_SLUG}/" >&2
echo "${B%/}/${PRW_SLUG}/index.html"
