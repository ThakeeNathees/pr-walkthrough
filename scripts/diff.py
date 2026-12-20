#!/usr/bin/env python3
"""Fetch a diff and write diff.json in the work folder (files -> hunks -> lines).

  diff.py --pr 523 [--repo owner/name]   # gh CLI: diff + PR metadata
  diff.py --base origin/main [--head HEAD]  # git diff base...head
  diff.py --diff-file changes.patch       # any unified diff

Prints each changed file with the new-side line ranges of its hunks, which is what
tour steps may reference.
"""
import argparse
import json
import re
import subprocess
import sys

from common import die, run, work_dir

HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)$")


def parse(raw: str) -> dict:
    files, cur, hunk = {}, None, None
    old_n = new_n = 0
    for line in raw.split("\n"):
        if line.startswith("diff --git "):
            m = re.match(r'^diff --git "?a/(.+?)"? "?b/(.+?)"?$', line)
            name = m.group(2) if m else line.split(" b/", 1)[-1]
            cur = {"name": name, "status": "modified", "old_name": None, "binary": False, "hunks": []}
            files[name] = cur
            hunk = None
            continue
        if cur is None:
            continue
        if hunk is None:
            if line.startswith("new file mode"):
                cur["status"] = "added"; continue
            if line.startswith("deleted file mode"):
                cur["status"] = "deleted"; continue
            if line.startswith("rename from "):
                cur["status"] = "renamed"; cur["old_name"] = line[12:]; continue
            if line.startswith("Binary files ") or line.startswith("GIT binary patch"):
                cur["binary"] = True; continue
        m = HUNK.match(line)
        if m:
            old_n, new_n = int(m.group(1)), int(m.group(2))
            hunk = {"header": line, "lines": []}
            cur["hunks"].append(hunk)
            continue
        if hunk is None:
            continue
        if line.startswith("+"):
            hunk["lines"].append(["a", None, new_n, line[1:]]); new_n += 1
        elif line.startswith("-"):
            # deleted lines carry the new-side position they sit before
            hunk["lines"].append(["d", old_n, new_n, line[1:]]); old_n += 1
        elif line.startswith(" "):
            hunk["lines"].append(["c", old_n, new_n, line[1:]]); old_n += 1; new_n += 1
    for f in files.values():
        f["add"] = sum(1 for h in f["hunks"] for l in h["lines"] if l[0] == "a")
        f["del"] = sum(1 for h in f["hunks"] for l in h["lines"] if l[0] == "d")
    return files


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--pr", type=int)
    g.add_argument("--base")
    g.add_argument("--diff-file")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--repo", help="owner/name (gh mode); defaults to the current repo")
    a = ap.parse_args()

    meta = {}
    try:
        if a.pr:
            repo = ["--repo", a.repo] if a.repo else []
            raw = run(["gh", "pr", "diff", str(a.pr), *repo])
            try:
                info = json.loads(run(["gh", "pr", "view", str(a.pr), *repo, "--json",
                                       "number,title,url,baseRefName,headRefOid"]))
                meta = {"number": info["number"], "title": info["title"], "url": info["url"],
                        "base": info["baseRefName"], "head_sha": info["headRefOid"]}
            except subprocess.CalledProcessError:
                meta = {"number": a.pr}
            if a.repo:
                meta["repo"] = a.repo
            elif meta.get("url"):
                m = re.match(r"https://github\.com/([^/]+/[^/]+)/pull/", meta["url"])
                if m:
                    meta["repo"] = m.group(1)
        elif a.base:
            raw = run(["git", "diff", "--no-color", "--no-ext-diff", f"{a.base}...{a.head}"])
            meta = {"base": a.base, "head_sha": run(["git", "rev-parse", a.head]).strip()}
        else:
            raw = open(a.diff_file).read()
    except FileNotFoundError as e:
        die(f"{e.filename} is not installed")
    except subprocess.CalledProcessError as e:
        die(f"{' '.join(e.cmd)} failed:\n{e.stderr.strip()}")

    files = parse(raw)
    if not files:
        die("the diff is empty")
    out = work_dir() / "diff.json"
    out.write_text(json.dumps({"meta": meta, "files": files}))

    print(f"wrote {out}")
    print(f"write the tour to: {out.parent / 'tour.json'}")
    if meta.get("title"):
        print(f"PR #{meta.get('number')}: {meta['title']}")
    print(f"{len(files)} changed files (new-side line ranges per hunk):")
    for name, f in files.items():
        tag = {"added": "new", "deleted": "deleted", "renamed": f"renamed from {f['old_name']}"}.get(f["status"], "")
        tag = (tag + ", " if tag else "") + ("binary" if f["binary"] else f"+{f['add']} -{f['del']}")
        ranges = []
        for h in f["hunks"]:
            nums = [l[2] for l in h["lines"] if l[0] != "d"]
            if nums:
                ranges.append(f"{nums[0]}-{nums[-1]}")
        print(f"  {name}  ({tag})  " + (", ".join(ranges) if ranges else "(no new-side lines)"))


if __name__ == "__main__":
    sys.exit(main())
