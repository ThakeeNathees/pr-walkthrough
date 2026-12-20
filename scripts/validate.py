#!/usr/bin/env python3
"""Check tour.json against diff.json (both in the work folder; workdir.py prints it).

Errors (exit 1) must be fixed. Warnings are printed; fix them or say why not.

  validate.py [--tour path] [--diff path] [--risky REGEX]
"""
import argparse
import os
import re
import sys
from pathlib import Path

from common import load_json, segments, work_dir

RISKY_DEFAULT = (r"auth|login|session|password|token|secret|permission|role|payment|billing|"
                 r"invoice|credit|refund|charge|settle|paddle|stripe|migration|schema\.prisma|"
                 r"security|crypto|delete|webhook")
RISKS = {"high", "medium", "low", "context"}
STEP_KEYS = {"title", "file", "lines", "risk", "explain", "decision", "doubt", "say"}
TOP_KEYS = {"version", "pr", "summary", "reasons_inferred", "flow", "also", "steps", "checks",
            "wrapup_say", "skipped_files"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tour")
    ap.add_argument("--diff")
    ap.add_argument("--risky", default=os.environ.get("PRW_RISKY_PATHS", RISKY_DEFAULT))
    a = ap.parse_args()
    wd = work_dir()
    tour = load_json(Path(a.tour) if a.tour else wd / "tour.json", "tour")
    files = load_json(Path(a.diff) if a.diff else wd / "diff.json", "diff (run diff.py first)")["files"]
    risky = re.compile(a.risky, re.I)
    errors, warns = [], []
    E, W = errors.append, warns.append

    if not isinstance(tour, dict):
        print("error: tour must be a JSON object"); return 1
    for k in tour:
        if k not in TOP_KEYS:
            E(f"unknown top-level key `{k}`")
    if tour.get("version") != 1:
        E("`version` must be 1")
    if not str(tour.get("summary", "")).strip():
        E("`summary` is required: one sentence on what the PR does and why")
    steps = tour.get("steps")
    if not isinstance(steps, list) or not steps:
        E("`steps` must be a non-empty list")
        steps = []
    n = len(steps)
    if n > 15:
        W(f"{n} steps is a lot; aim for 4-12 (one step per idea, not per file)")

    covered = set()
    for i, s in enumerate(steps, 1):
        p = f"step {i}"
        if not isinstance(s, dict):
            E(f"{p}: must be an object"); continue
        for k in s:
            if k not in STEP_KEYS:
                E(f"{p}: unknown key `{k}`")
        for k in ("title", "file", "explain", "say"):
            if not (s.get(k) if isinstance(s.get(k), list) else str(s.get(k, "")).strip()):
                E(f"{p}: `{k}` is required")
        if s.get("risk") not in RISKS:
            E(f"{p}: `risk` must be one of {sorted(RISKS)}")
        f = s.get("file")
        lines = s.get("lines")
        if f and f not in files:
            close = [x for x in files if x.endswith("/" + f.split("/")[-1])]
            E(f"{p}: `{f}` is not in the diff" + (f" (did you mean {close[0]}?)" if close else ""))
        elif f:
            covered.add(f)
            fd = files[f]
            if not (isinstance(lines, list) and len(lines) == 2 and all(isinstance(x, int) for x in lines)
                    and 1 <= lines[0] <= lines[1]):
                E(f"{p}: `lines` must be [start, end] with 1 <= start <= end")
            elif fd["binary"] or not fd["hunks"]:
                W(f"{p}: `{f}` has no text hunks to show")
            else:
                a_, b_ = lines
                shown = [l for h in fd["hunks"] for l in h["lines"] if l[0] != "d" and a_ <= l[2] <= b_]
                changed = [l for h in fd["hunks"] for l in h["lines"]
                           if l[0] != "c" and a_ <= l[2] <= b_ + (1 if l[0] == "d" else 0)]
                if not shown:
                    ranges = []
                    for h in fd["hunks"]:
                        nums = [l[2] for l in h["lines"] if l[0] != "d"]
                        if nums:
                            ranges.append(f"{nums[0]}-{nums[-1]}")
                    E(f"{p}: lines {a_}-{b_} are not in any hunk of `{f}`; hunks cover {', '.join(ranges)}")
                elif not changed:
                    W(f"{p}: lines {a_}-{b_} of `{f}` contain only unchanged context lines")
        segs = segments(s)
        if isinstance(s.get("say"), list):
            if not segs:
                E(f"{p}: `say` is an empty list")
            if len(segs) > 7:
                W(f"{p}: {len(segs)} narration segments; 3-5 per step reads best (the box should not jump constantly)")
            new_lines = {}
            if f in files:
                new_lines = {l[2]: l[3] for h in files[f]["hunks"] for l in h["lines"] if l[0] != "d"}
            for j, seg in enumerate(segs, 1):
                q = f"{p}.{j}"
                if not seg["text"]:
                    E(f"{q}: segment `text` is required")
                sl = seg["lines"]
                if not (isinstance(sl, list) and len(sl) == 2 and all(isinstance(x, int) for x in sl) and 1 <= sl[0] <= sl[1]):
                    E(f"{q}: segment `lines` must be [start, end]"); continue
                if new_lines:
                    shown = [n for n in new_lines if sl[0] <= n <= sl[1]]
                    if not shown:
                        E(f"{q}: lines {sl[0]}-{sl[1]} are not shown in the diff of `{f}`")
                    elif isinstance(lines, list) and len(lines) == 2 and not (lines[0] <= sl[0] and sl[1] <= lines[1]):
                        W(f"{q}: lines {sl[0]}-{sl[1]} fall outside the step's lines {lines[0]}-{lines[1]}")
                    if seg.get("focus") and shown and not any(seg["focus"] in new_lines[n] for n in shown):
                        E(f"{q}: focus text {seg['focus']!r} does not appear on lines {sl[0]}-{sl[1]} (copy it exactly)")
        say = " ".join(x["text"] for x in segs)
        words = len(say.split())
        if words > 120:
            W(f"{p}: narration is {words} words; keep it under ~90 so a step stays short")
        elif 0 < words < 12:
            W(f"{p}: narration is only {words} words; say what changed and why")
        if "`" in say or re.search(r"\w\(\)|=>|::|\{\s*\w+\s*:", say):
            W(f"{p}: narration looks like it reads code aloud; describe it in words")
        if f and risky.search(f) and s.get("risk") in ("low", "context"):
            W(f"{p}: `{f}` looks risky (matches the risky-path pattern) but risk is `{s.get('risk')}`")
        if s.get("risk") == "high" and not str(s.get("doubt", "")).strip():
            W(f"{p}: high-risk step has no `doubt`; say what could go wrong, or why nothing can")
        for k in ("explain", "decision", "doubt"):
            if re.search(r"<\s*/?\s*[a-zA-Z][^>]*>", str(s.get(k, ""))):
                W(f"{p}: `{k}` contains HTML; use plain text and `backticks` (HTML is shown literally)")

    skipped = {x.get("file") for x in tour.get("skipped_files", []) if isinstance(x, dict)}
    for x in tour.get("skipped_files", []):
        if not isinstance(x, dict) or not str(x.get("reason", "")).strip():
            E("every `skipped_files` entry needs `file` and `reason`")
        elif x["file"] not in files:
            W(f"skipped file `{x['file']}` is not in the diff")
    for fname in files:
        if fname not in covered and fname not in skipped:
            E(f"`{fname}` is changed but no step covers it; add a step or list it in `skipped_files` with a reason")

    for key in ("flow", "also"):
        for node in tour.get(key, []) or []:
            st = node.get("step") if isinstance(node, dict) else None
            if not isinstance(st, int) or not 1 <= st <= n:
                E(f"`{key}` box {node!r} must link to a step number between 1 and {n}")
    if not tour.get("checks"):
        W("no `checks`: list what a human should verify before trusting the PR")

    for w in warns:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    print(f"\n{len(errors)} errors, {len(warns)} warnings, {n} steps, "
          f"{len(covered)}/{len(files)} files covered, {len(skipped & set(files))} skipped")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
