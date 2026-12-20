---
name: pr-walkthrough
description: Turn a pull request into a narrated, step-by-step walkthrough page (explanation beside the real diff, optional voice) and link it from a PR comment. Use when you open or update a pull request you wrote, or when asked to explain or walk through a PR.
---

# PR walkthrough

You write one file, `tour.json`, that explains a pull request as an ordered story.
The scripts turn it into a web page (explanation on the left, the real diff on the
right, optional narration you can play), publish it if credentials exist, and keep
one up-to-date comment on the PR that links to it.

You never write HTML. The page is a fixed template; your only creative job is the tour.

Paths below are relative to this skill's folder (`$SKILL`). Work files (decision log, tour,
diff, built page) live in a per-checkout folder in the user cache, never in the repository:
`python3 $SKILL/scripts/workdir.py` prints it. Below it is called `$WORK`.

## Phase 1 — while you write the code: keep a decision log

Each time you make a real choice, append one line to `$WORK/decisions.md`:

```
- chose X over Y because Z            (a decision)
- unsure whether refunds cover failed parses; left as is   (a doubt)
```

Real choices: rejecting an approach, picking a data shape or lock strategy, working
around a limitation, skipping something on purpose, anything you are not sure about.
Write it at the moment you decide. This log is the honest source of the "why";
reconstructing reasons afterwards from the diff tends to invent tidy stories.

If you are explaining a PR you did not write, skip this phase and say in the tour
summary that the reasons are inferred from the diff.

## Phase 2 — when the PR exists (or is updated): write the tour

1. Get the diff:
   ```
   python3 $SKILL/scripts/diff.py --pr <number>          # uses the gh CLI
   # or, without a PR yet:
   python3 $SKILL/scripts/diff.py --base origin/main     # git diff base...HEAD
   ```
   This writes `$WORK/diff.json`, prints the path to write the tour to, and lists every
   changed file with the new-side line ranges you may reference.

2. Write `$WORK/tour.json`. Shape (full schema: `tour.schema.json`,
   complete example: `examples/hono-4382.tour.json`):
   ```json
   {
     "version": 1,
     "pr": { "number": 42, "title": "…", "repo": "owner/name" },
     "summary": "One sentence: what was wrong or missing, and what the PR does about it.",
     "flow": [ { "label": "Upload request", "step": 1 }, { "label": "…", "step": 3 } ],
     "steps": [
       {
         "title": "Cap the size before reading the body",
         "file": "src/upload.ts",
         "lines": [15, 25],
         "risk": "high",
         "explain": "Plain text. Use `backticks` for code.",
         "decision": "What was chosen and what was rejected (from your log).",
         "doubt": "Optional. What could go wrong or what you are unsure about.",
         "say": [
           { "text": "The limit is checked before any of the body is read.", "lines": [18, 19],
             "focus": "if (length > MAX_BYTES)" },
           { "text": "Larger requests are turned away with a clear error.", "lines": [24, 24],
             "focus": "status: 413" }
         ]
       }
     ],
     "checks": [ "Things a human should verify before trusting this PR." ],
     "wrapup_say": "Optional narration for the final checklist step.",
     "skipped_files": [ { "file": "pnpm-lock.yaml", "reason": "lockfile" } ]
   }
   ```

3. Validate, fix, repeat until it passes:
   ```
   python3 $SKILL/scripts/validate.py
   ```

4. Build, publish, comment — one command:
   ```
   bash $SKILL/scripts/run.sh --pr <number>
   ```
   It renders audio (if a TTS engine is set up), builds `$WORK/dist/`,
   publishes it (if a host is configured), and creates or updates the PR
   comment. Every optional part that is not configured is skipped with a message,
   never an error. Add `--dry-run` to print the comment instead of posting it.

When you push more commits to the same PR, update the tour (lines move!) and run
`run.sh` again; it edits the same comment instead of adding a new one.

## How to write a good tour

`flow` is optional and only draws the diagram in the PR comment; the page itself is a
GitHub-style review screen (file tree, every diff in one scroll, a callout that follows the
code being explained, or a pinned side panel).

**Order steps the way a reviewer should read them, not alphabetically:**
1. Why: the problem or goal (often a comment or the first lines of the core file).
2. The core change: the new idea everything else depends on.
3. Callers / wiring: how the rest of the code uses it.
4. Side fixes: other places touched for the same reason.
5. Guards: lint rules, validation, config that keeps the fix in place.
6. Tests: what they actually prove, and what they do not.
The checklist (`checks`) becomes an automatic final step.

**Steps**
- 4–12 steps for a normal PR. One step = one idea, not one file. A file may appear
  in several steps; a tiny file may share a step with its neighbour (pick the main one
  for `file`).
- `lines` are new-side line numbers from `diff.py`'s output and must overlap changed
  lines. Point at the lines you are talking about, not the whole file, unless the step
  really is about the whole file.
- Every changed file must be covered by a step or listed in `skipped_files` with a
  reason (lockfiles, generated code, snapshots, pure renames).
- `risk`: `high` for money, credits, billing, auth, permissions, security, data
  deletion, migrations; `medium` for core logic and public interfaces; `low` for tests,
  docs, small wiring; `context` for a step that only sets the scene.
- `doubt` is the most valuable field for the reader. Be specific: unbounded queries,
  missing limits, untested branches, assumptions about production, behaviour changes.
  Do not invent doubts to fill space.

**Narration (`say`)**
- Split it into 3–5 segments. While a segment plays, the page draws a box around what it
  talks about, like someone pointing at the screen. Each segment has `lines` (the lines it is
  about, inside the step's range) and, when it is about one specific expression, `focus`: text
  copied exactly from one of those lines, so the box circles just that. Point at what a
  listener should look at *right now*; do not box the whole step every time.
- A plain string also works (one segment over the whole step), but the box then cannot move.
- Written to be heard: short sentences, plain words, 40–90 words per step in total.
- Do not read code aloud. Say "the pattern builder", not `containsPattern(search)`.
  Spell out symbols when needed ("the pipe character", "error twelve sixty-seven").
- Say the doubt out loud if there is one; listeners skip reading.

**Honesty**
- `decision` comes from your Phase 1 log. If there is no log entry for a step, describe
  what the code does and leave `decision` out rather than guessing a reason.
- Never put secrets, tokens, customer data or environment values in the tour.

## Publishing and privacy

The hosting config says where pages go (`run.sh` handles it): `.pr-walkthrough.json` in the
repository if the team committed one, else `~/.config/pr-walkthrough/config.json`. With no
config, nothing is published: the PR comment still carries the summary, steps and checklist,
and the page stays at `$WORK/dist/index.html`.

Choosing a host is the operator's decision. Do not create or change either config file,
switch hosts, or set `PRW_SITE_PRIVATE` / `PRW_ALLOW_PUBLIC` unless the user asked you to
(then use `scripts/init.py`). The page contains source code, so the scripts refuse to publish
to a host not declared private. If you were not given credentials, do not look for them.
If publishing is skipped, say why and give the local path (and the zip path for `attach`).

## What to tell the user when you are done

- The page URL (or the local path of `$WORK/dist/index.html` if not published).
- The PR comment URL.
- Anything the validator warned about that you chose not to fix, and why.
