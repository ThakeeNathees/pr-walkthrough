# Hosts

A host is one small script, `hosts/<name>.sh`, that uploads the built page and prints its URL.
Pick one with `scripts/init.py` (writes `.pr-walkthrough.json` to commit, or with `--user` a config in `~/.config/pr-walkthrough/`).

| Host | Setup | Link | Who can open it |
|---|---|---|---|
| `none` (default) | nothing | none; the comment still has summary, flow, steps, checks | — |
| `attach` | `gh extension install drogers0/gh-image` | ⬇ zip on the PR (unzip, open the HTML) | people with repo access |
| `sftp` | SSH key + a web folder (Hostinger, any VPS) | ▶ `<base_url>/pr-<n>/` | whoever your folder allows (protect it) |
| `cloudflare` | Pages project + API token | ▶ `https://pr-<n>.<project>.pages.dev` | private with Cloudflare Access |
| `s3` | bucket + `aws` CLI + a URL in front | ▶ `<base_url>/pr-<n>/index.html` | whatever you put in front |
| `netlify-temp` | nothing | ▶ temporary | anyone (public, deleted after ~1 hour) |
| `command` | your own shell command | ▶ whatever it prints | up to you |

```bash
python3 scripts/init.py --host attach
python3 scripts/init.py --host sftp --private --opt target=u123@1.2.3.4:/home/u123/public_html/walkthroughs \
        --opt base_url=https://walkthroughs.example.com --opt port=65002
python3 scripts/init.py --host cloudflare --private --opt project=pr-walkthroughs
python3 scripts/init.py --host command --private --command './my-upload.sh "$PRW_DIST" "$PRW_SLUG"'
```

The page contains code from the diff, so every host except `attach` needs `--private`
(it sits behind a login) or `--allow-public` (the code may be public). Secrets never go in
the config; hosts read them from the environment.

## Write your own

Copy `_template.sh` to `hosts/<name>.sh`. The contract:

- **Input (env):** `PRW_DIST` folder to upload (`index.html`, `audio/`), `PRW_SLUG` (`pr-523`),
  `PRW_PR`, `PRW_REPO_ROOT`, and every key under `"options"` as `PRW_OPT_<KEY>`.
- **Output:** print the page URL as the last `https://` URL in your output. A URL ending in
  `.zip` is shown as a download.
- **Exit codes:** `0` published · `3` not configured (the run goes on without a link) · other = failure.

That's all `publish.py` needs; it handles the privacy check, logging and the PR comment.
