#!/usr/bin/env python3
"""Write .pr-walkthrough.json (the repo's hosting choice). No secrets go in this file.

  init.py --host attach
  init.py --host sftp --private --opt target=u123@1.2.3.4:/home/u123/public_html/walkthroughs \\
          --opt base_url=https://walkthroughs.example.com --opt port=65002
  init.py --host cloudflare --private --opt project=pr-walkthroughs
  init.py --host command --private --command './deploy-walkthrough.sh "$PRW_DIST" "$PRW_SLUG"'
  init.py --show

By default this writes .pr-walkthrough.json in the repo: commit it so every agent and teammate
uses the same host. With --user it writes ~/.config/pr-walkthrough/config.json instead, so
nothing is added to the repo. Secrets (API tokens, SSH keys, cloud credentials) stay in the
environment either way.
"""
import argparse
import json
import sys
from pathlib import Path

from common import SKILL_DIR, repo_root, user_config_path

NEEDS = {"sftp": ["target", "base_url"], "s3": ["bucket", "base_url"], "cloudflare": ["project"]}
SECRET_HINT = ("token", "secret", "password", "passwd", "key", "credential")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host")
    ap.add_argument("--private", action="store_true", help="the host is behind a login")
    ap.add_argument("--allow-public", action="store_true", help="pages may be public (public repos)")
    ap.add_argument("--opt", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--command", help="for --host command: shell command that uploads $PRW_DIST and prints the URL")
    ap.add_argument("--user", action="store_true", help="write ~/.config/pr-walkthrough/config.json instead of a file in the repo")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    path = user_config_path() if a.user else repo_root() / ".pr-walkthrough.json"

    if a.show:
        from common import config_path
        p = config_path()
        print(f"{p}:\n{p.read_text()}" if p.exists() else "no config; host is `none`")
        return 0
    known = sorted(p.stem for p in (SKILL_DIR / "scripts" / "hosts").glob("*.sh") if not p.stem.startswith("_"))
    if a.host not in known + ["command", "none"]:
        print(f"error: --host must be one of {', '.join(known + ['command', 'none'])}", file=sys.stderr)
        return 2
    opts = {}
    for kv in a.opt:
        if "=" not in kv:
            print(f"error: --opt {kv!r} must be KEY=VALUE", file=sys.stderr); return 2
        k, v = kv.split("=", 1)
        if any(h in k.lower() for h in SECRET_HINT):
            print(f"error: `{k}` looks like a secret; put it in an environment variable, not in this file",
                  file=sys.stderr); return 2
        opts[k] = v
    missing = [k for k in NEEDS.get(a.host, []) if k not in opts]
    if missing:
        print(f"error: --host {a.host} needs " + ", ".join(f"--opt {k}=..." for k in missing), file=sys.stderr)
        return 2
    if a.host == "command" and not a.command:
        print("error: --host command needs --command", file=sys.stderr); return 2

    cfg = {"host": a.host}
    if a.private: cfg["private"] = True
    if a.allow_public: cfg["allow_public"] = True
    if opts: cfg["options"] = opts
    if a.command: cfg["command"] = a.command
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2) + "\n")
    print(f"wrote {path}:\n{json.dumps(cfg, indent=2)}")
    if a.host not in ("none", "attach", "netlify-temp") and not (a.private or a.allow_public):
        print("note: publishing will be refused until you add --private (host behind a login) "
              "or --allow-public, because the page contains code.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
