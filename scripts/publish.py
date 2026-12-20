#!/usr/bin/env python3
"""Publish <work folder>/dist with a pluggable host and write the link to url.txt.

  publish.py --pr 523

The host comes from PRW_HOST, else `host` in the config (see common.config_path),
else `none`. Each host is a script in scripts/hosts/<name>.sh (see hosts/README.md);
`command` runs PRW_PUBLISH_CMD instead. Options from the config's `options` object
reach the host script as PRW_OPT_<KEY> (env vars of the same name win).

Exit codes of a host script: 0 = published (last https URL printed is the link),
3 = not configured (skipped, not an error), anything else = failure.
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from common import SKILL_DIR, config_path, repo_root, work_dir

HOSTS = SKILL_DIR / "scripts" / "hosts"
# Hosts whose links only people with access to the repository can open.
REPO_PRIVATE = {"attach"}
# Hosts that are public by design.
ALWAYS_PUBLIC = {"netlify-temp"}


def truthy(v) -> bool:
    return str(v).strip().lower() in ("1", "true", "yes", "on")


def load_config() -> dict:
    p = config_path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except json.JSONDecodeError as e:
        print(f"error: {p} is not valid JSON: {e}", file=sys.stderr)
        sys.exit(1)


def single_file_zip(wd: Path, pr: str) -> Path:
    """One self-contained index.html (audio embedded) inside a zip, for attaching to the PR."""
    dist = wd / "dist"
    html = (dist / "index.html").read_text()
    manifest = dist / "audio" / "manifest.json"
    if manifest.exists():
        for step in json.loads(manifest.read_text()).get("files", []):
            for rel in step if isinstance(step, list) else [step]:
                f = dist / rel
                if f.exists():
                    mime = "audio/mpeg" if f.suffix == ".mp3" else "audio/wav"
                    uri = f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode()
                    html = html.replace(json.dumps(rel), json.dumps(uri), 1)
    out = wd / f"pr-{pr}-walkthrough.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"pr-{pr}-walkthrough.html", html)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pr", required=True)
    a = ap.parse_args()
    wd = work_dir()
    for name in ("url.txt", "url_kind.txt"):
        (wd / name).unlink(missing_ok=True)
    if not (wd / "dist" / "index.html").exists():
        print("error: dist/index.html missing; run build.py first", file=sys.stderr)
        return 1

    cfg = load_config()
    host = os.environ.get("PRW_HOST") or cfg.get("host") or "none"
    private = truthy(os.environ.get("PRW_SITE_PRIVATE", cfg.get("private", "")))
    allow_public = truthy(os.environ.get("PRW_ALLOW_PUBLIC", cfg.get("allow_public", "")))
    local = wd / "dist" / "index.html"

    if host == "none":
        print(f"publish skipped: no host configured; the page is at {local}")
        return 0
    script = None
    if host == "command":
        if not os.environ.get("PRW_PUBLISH_CMD") and not cfg.get("command"):
            print("publish skipped: host is `command` but PRW_PUBLISH_CMD / config `command` is empty")
            return 0
    else:
        script = HOSTS / f"{host}.sh"
        if host.startswith("_") or not script.exists():
            known = sorted(p.stem for p in HOSTS.glob("*.sh") if not p.stem.startswith("_"))
            print(f"error: unknown host `{host}` (built in: {', '.join(known)}, command, none)", file=sys.stderr)
            return 2

    # The page contains source code from the diff: never publish it somewhere public by accident.
    if host in ALWAYS_PUBLIC and not allow_public:
        print(f"publish skipped: `{host}` pages are public; set allow_public (PRW_ALLOW_PUBLIC=1) if the code may be public")
        return 0
    if host not in REPO_PRIVATE | ALWAYS_PUBLIC and not (private or allow_public):
        print(f"publish skipped: `{host}` is not declared private. Put it behind a login and set "
              f"\"private\": true (PRW_SITE_PRIVATE=1), or set allow_public for a public repo.")
        return 0

    env = dict(os.environ)
    env.update(PRW_DIST=str(wd / "dist"), PRW_PR=str(a.pr), PRW_SLUG=f"pr-{a.pr}", PRW_WORK=str(wd),
               PRW_REPO_ROOT=str(repo_root()))
    for k, v in (cfg.get("options") or {}).items():
        key = "PRW_OPT_" + re.sub(r"[^A-Za-z0-9]", "_", k).upper()
        env.setdefault(key, str(v))
    if host == "attach":
        z = single_file_zip(wd, a.pr)
        env["PRW_ZIP"] = str(z)
        print(f"made {z} ({z.stat().st_size // 1024} KB)")

    cmd = ["bash", "-c", env.get("PRW_PUBLISH_CMD") or cfg.get("command")] if host == "command" else ["bash", str(script)]
    log = wd / "publish.log"
    with log.open("w") as lf:
        p = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        out = []
        for line in p.stdout:
            sys.stdout.write(line); lf.write(line); out.append(line)
        code = p.wait()
    if code == 3:
        print(f"publish skipped by `{host}` (see the message above); the page is at {local}")
        return 0
    if code != 0:
        print(f"error: host `{host}` failed with exit code {code} (log: {log})", file=sys.stderr)
        return 1
    urls = re.findall(r"https?://[^\s\"'<>)\]]+", "".join(out))
    if not urls:
        print(f"error: host `{host}` finished but printed no URL (log: {log})", file=sys.stderr)
        return 1
    url = urls[-1]
    kind = "download" if host == "attach" or url.lower().endswith(".zip") else "page"
    (wd / "url.txt").write_text(url + "\n")
    (wd / "url_kind.txt").write_text(kind + "\n")
    print(f"published ({kind}): {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
