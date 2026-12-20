#!/usr/bin/env python3
"""Build <work folder>/dist/index.html from the template, tour.json and diff.json.

Audio from tts.py (dist/audio/) is used when it matches the tour's steps; otherwise
the page falls back to the browser's built-in voice.
"""
import json
import sys

from common import SKILL_DIR, full_steps, load_json, work_dir


def main():
    wd = work_dir()
    tour = load_json(wd / "tour.json", "tour")
    diff = load_json(wd / "diff.json", "diff (run diff.py first)")
    pr = {**diff.get("meta", {}), **(tour.get("pr") or {})}  # the tour wins, the diff fills gaps
    if not str(pr.get("url") or "").startswith("https://") and pr.get("repo") and pr.get("number"):
        pr["url"] = f"https://github.com/{pr['repo']}/pull/{pr['number']}"
    if not str(pr.get("url") or "").startswith("https://"):
        pr.pop("url", None)  # never put another kind of link on the page
    tour["pr"] = pr
    steps = full_steps(tour)

    files_used = {s["file"] for s in steps if s.get("file")}
    missing = sorted(f for f in files_used if f not in diff["files"])
    if missing:
        print("error: steps reference files that are not in the diff: " + ", ".join(missing)
              + " (run validate.py)", file=sys.stderr)
        return 1

    audio, voice = None, None
    manifest = wd / "dist" / "audio" / "manifest.json"
    if manifest.exists():
        m = json.loads(manifest.read_text())
        fs = m.get("files", [])
        if len(fs) == len(steps) and all(isinstance(f, list) and len(f) == len(s["segments"])
                                         for f, s in zip(fs, steps)):
            audio, voice = m["files"], f"Kokoro, voice {m.get('voice')}"
        else:
            print("note: audio does not match the current steps (rerun tts.py); using the browser voice")

    data = {"tour": tour, "steps": steps, "files": diff["files"], "audio": audio, "voice": voice}
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    html = (SKILL_DIR / "template.html").read_text()
    if "/*DATA*/null" not in html:
        print("error: template.html has no /*DATA*/null placeholder", file=sys.stderr)
        return 1
    dist = wd / "dist"
    dist.mkdir(exist_ok=True)
    (dist / "index.html").write_text(html.replace("/*DATA*/null", blob))
    # Cloudflare Pages / Netlify style headers: keep walkthroughs out of search engines
    (dist / "_headers").write_text("/*\n  X-Robots-Tag: noindex, nofollow\n  Referrer-Policy: no-referrer\n")
    print(f"built {dist / 'index.html'} ({len(steps)} steps, "
          f"{'recorded audio' if audio else 'browser voice'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
