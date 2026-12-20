<div align="center">

# pr-walkthrough

**Stop reviewing pull requests top to bottom.**

Your coding agent turns a PR into a narrated tour: the diff, in the order it makes sense,
with a voice explaining it and a box pointing at the line that matters.

### [▶ Try the live demo](https://thakeenathees.github.io/pr-walkthrough/)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab.svg)
![Agent skill](https://img.shields.io/badge/agent-skill-d1242f.svg)

[![A walkthrough of a Vite pull request](assets/screenshot.png)](https://thakeenathees.github.io/pr-walkthrough/)

<sub>The demo explains <a href="https://github.com/vitejs/vite/pull/20916">vitejs/vite#20916</a>: browser errors forwarded to your dev server terminal.</sub>

</div>

## Why

GitHub lists changed files alphabetically. A feature doesn't happen alphabetically: it starts
in one place, crosses three layers and ends somewhere you'd never have looked first.

| | |
|---|---|
| 🧭 **Reading order** | The goal, then the core change, then wiring, side effects and tests |
| 🔴 **Points at code** | A box moves over the exact expression being explained |
| 🔊 **Narrated** | Offline voice (Kokoro), with speed control and auto-advance |
| ⚠️ **Honest** | Each step has a risk level, and doubts are said out loud |
| 🔌 **Yours to host** | One static page: Cloudflare, S3, your own server, or a zip on the PR |

## How it works

```mermaid
flowchart LR
  PR[Pull request] --> D[diff.py] --> A[Your agent writes<br/>tour.json] --> V[validate.py] --> B[tts.py + build.py] --> P[Page + PR comment]
```

The agent writes one file (`tour.json`); scripts do the rest. It works with any coding agent
that can read a `SKILL.md` and run shell commands (Claude Code, Codex, Cursor, Gemini CLI, …).
See [`SKILL.md`](SKILL.md) for what the agent does, and
[`examples/hono-4382.tour.json`](examples/hono-4382.tour.json) for a small example tour.

Syntax highlighting and fonts load from cdnjs and Google Fonts; offline, the page still works
with plain code.

## Quick start

```bash
git clone https://github.com/ThakeeNathees/pr-walkthrough ~/.claude/skills/pr-walkthrough
```

Then ask your agent: *"create a walkthrough for PR 123"*.

## Install

Copy this folder wherever your agent loads skills from, for example:

| Agent | Location |
|---|---|
| Claude Code | `.claude/skills/pr-walkthrough/` (repo) or `~/.claude/skills/pr-walkthrough/` |
| Others | anywhere; tell the agent in its instructions file (`AGENTS.md` etc.): "Before opening a PR, follow `path/to/pr-walkthrough/SKILL.md`." |

To make it automatic, add one line to your repo's agent instructions:
> Every pull request you open or update runs the pr-walkthrough skill.

## Requirements

| What | Needed for | Required? |
|---|---|---|
| Python 3.9+ | all scripts (standard library only) | yes |
| `git`, `gh` (logged in) | reading the diff, posting the comment | yes |
| `pip install kokoro-onnx soundfile` + model files | narration audio | no: falls back to the browser's voice |
| `ffmpeg` | MP3 instead of WAV (smaller) | no |
| Node.js (`npx`) | publishing with wrangler or netlify-cli | only to publish |

Kokoro model files (`kokoro-v1.0.onnx`, `voices-v1.0.bin`, ~350 MB): put them in
`~/.cache/pr-walkthrough/kokoro/` or set `PRW_KOKORO_DIR`. Or run
`python3 scripts/tts.py --download` once.

## Where files go

Nothing is written inside your repository. Work files (tour, diff, built page) go to
`~/.cache/pr-walkthrough/work/<repo>-<hash>/`, one folder per checkout or worktree, so agents
working in parallel never collide; `python3 scripts/workdir.py` prints it and `--clean` deletes
it. Narration audio is cached in `~/.cache/pr-walkthrough/audio/` and reused across repos.
The only repo file is the optional, committed `.pr-walkthrough.json` (see Hosting).

## Settings (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `PRW_VOICE` | `am_michael` | Kokoro voice (`am_adam`, `am_fenrir`, `bm_george`, `af_heart`, …) |
| `PRW_SPEED` | `1.0` | narration speed |
| `PRW_KOKORO_DIR` | `~/.cache/pr-walkthrough/kokoro` | model files |
| `PRW_HOST` | `host` in `.pr-walkthrough.json`, else `none` | override the host for one run |
| `PRW_SITE_PRIVATE`, `PRW_ALLOW_PUBLIC` | from the config | override `private` / `allow_public` for one run |
| `PRW_RISKY_PATHS` | auth, billing, credits, migrations… | regex of paths that should not be low risk |
| `PRW_WORK_DIR` | `~/.cache/pr-walkthrough/work/<repo>-<hash>` | work folder (one per checkout; never inside the repo) |
| `PRW_CONFIG` | repo `.pr-walkthrough.json`, else `~/.config/pr-walkthrough/config.json` | hosting config file |

## Hosting (bring your own)

Pick a host once. By default this writes `.pr-walkthrough.json` in the repo, to commit so the
whole team uses the same host; add `--user` to write `~/.config/pr-walkthrough/config.json`
instead and add nothing to the repo. No secrets go in either file.

```bash
python3 scripts/init.py --host attach        # zip attached to the PR, no hosting at all
python3 scripts/init.py --host sftp --private --opt target=user@host:/path/walkthroughs \
        --opt base_url=https://walkthroughs.example.com   # Hostinger or any server with SSH
python3 scripts/init.py --host cloudflare --private --opt project=pr-walkthroughs
python3 scripts/init.py --host command --private --command './my-upload.sh "$PRW_DIST" "$PRW_SLUG"'
```

Built in: `none` (default), `attach`, `sftp`, `cloudflare`, `s3`, `netlify-temp`, `command`.
Any other host is one small script: see `scripts/hosts/README.md` for the table, the setup of
each, and the three-line contract for writing your own.

The page contains code from the diff, so publishing is refused unless the host is declared
private (behind a login) or public pages are allowed. `attach` needs neither: in a private repo
only people with access can download the zip.

**Cloudflare Pages + Access** (free up to 50 users), one-time setup:
1. `npx wrangler pages project create pr-walkthroughs --production-branch main`
2. Zero Trust → Access → Applications → self-hosted app for `*.pr-walkthroughs.pages.dev` and
   `pr-walkthroughs.pages.dev`, allowing your team's emails or GitHub login.
3. An API token with only **Cloudflare Pages: Edit**; export `CLOUDFLARE_API_TOKEN` and
   `CLOUDFLARE_ACCOUNT_ID`.

**Your own server (sftp)**: point `target` at a folder your web server serves, protect that folder
with a login (for Apache/Hostinger, an `.htaccess` basic-auth file or the panel's password
protection), and use an SSH key. Hostinger's SSH port is often 65002 (`--opt port=65002`).

## Try it on an existing PR

```bash
cd your-repo
S=path/to/pr-walkthrough
python3 $S/scripts/diff.py --pr 123
# write the tour to the path diff.py prints (or ask your agent to, following SKILL.md)
python3 $S/scripts/validate.py
bash $S/scripts/run.sh --pr 123 --dry-run     # prints the comment, posts nothing
bash $S/scripts/run.sh --pr 123               # publishes (if configured) and comments
```

## Files

```
SKILL.md            instructions for the agent
template.html       the page (fixed; build.py fills in the data)
tour.schema.json    the shape of tour.json
examples/           a complete tour for a real PR
demo/               the live demo's data (vitejs/vite#20916); build.sh rebuilds it from template.html
scripts/
  workdir.py        prints (or --clean removes) the work folder for this checkout
  diff.py           diff -> diff.json in the work folder (+ hunk ranges to reference)
  validate.py       checks the tour against the diff (lines exist, files covered, risk)
  tts.py            Kokoro narration, one file per step (cached between runs)
  build.py          template + tour + diff + audio -> <work folder>/dist/
  init.py           writes the hosting config (which host, its options)
  publish.py        runs the chosen host, enforces the privacy rule, records the link
  hosts/*.sh        attach, sftp, cloudflare, s3, netlify-temp, plus _template.sh
  comment.py        creates or updates one PR comment (found again by a hidden marker)
  run.sh            validate -> audio -> build -> publish -> comment
```

## Developing this skill

The example tour explains [honojs/hono#4382](https://github.com/honojs/hono/pull/4382). Build it
into a scratch folder, so your own work folder is left alone:

```bash
export PRW_WORK_DIR=$(mktemp -d)
python3 scripts/diff.py --pr 4382 --repo honojs/hono
cp examples/hono-4382.tour.json "$PRW_WORK_DIR/tour.json"
python3 scripts/validate.py
python3 scripts/tts.py            # optional: narration
python3 scripts/build.py          # page: $PRW_WORK_DIR/dist/index.html
```

### The live demo

The [live demo](https://thakeenathees.github.io/pr-walkthrough/) is built from `template.html` and
the data in `demo/` by `.github/workflows/demo.yml` on every push to `main`, so a template change
updates the demo in the same pull request. Build it locally with `demo/build.sh <folder>`.

## License

[MIT](LICENSE). The example tour quotes code from [Hono](https://github.com/honojs/hono), and the
screenshot and demo show code from [Vite](https://github.com/vitejs/vite), both MIT-licensed.
