"""Shared helpers for the pr-walkthrough scripts. Standard library only."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent


def repo_root() -> Path:
    try:
        out = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, check=True).stdout.strip()
        return Path(out)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return Path.cwd()


def cache_root() -> Path:
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "pr-walkthrough"


def work_dir() -> Path:
    """Per-checkout work folder in the user cache, never inside the repository:
    ~/.cache/pr-walkthrough/work/<repo-folder>-<hash of its path>/ (override with PRW_WORK_DIR).
    Each checkout or worktree gets its own, so agents working in parallel don't collide."""
    if os.environ.get("PRW_WORK_DIR"):
        d = Path(os.environ["PRW_WORK_DIR"]).expanduser()
    else:
        root = repo_root().resolve()
        tag = hashlib.sha1(str(root).encode()).hexdigest()[:8]
        d = cache_root() / "work" / f"{root.name}-{tag}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def config_path():
    """Hosting config: PRW_CONFIG, else .pr-walkthrough.json in the repo (shared with the team,
    commit it), else ~/.config/pr-walkthrough/config.json (just you, nothing in the repo)."""
    if os.environ.get("PRW_CONFIG"):
        return Path(os.environ["PRW_CONFIG"]).expanduser()
    repo = repo_root() / ".pr-walkthrough.json"
    if repo.exists():
        return repo
    return user_config_path()


def user_config_path() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "pr-walkthrough" / "config.json"


def load_json(path: Path, what: str):
    if not path.exists():
        die(f"{what} not found at {path}")
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as e:
        die(f"{what} at {path} is not valid JSON: {e}")


def die(msg: str, code: int = 1):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def run(cmd, **kw) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, check=True, **kw).stdout


def segments(step: dict) -> list:
    """A step's narration as [{text, lines, focus}]. `say` may be a string (one segment over
    the whole step) or a list of segments, each pointing at its own lines."""
    say = step.get("say")
    if isinstance(say, list):
        return [{"text": str(x.get("text", "")).strip(), "lines": x.get("lines") or step.get("lines"),
                 "focus": x.get("focus")} for x in say if isinstance(x, dict)]
    return [{"text": str(say or "").strip(), "lines": step.get("lines"), "focus": None}]


def say_text(step: dict) -> str:
    return " ".join(x["text"] for x in segments(step))


def full_steps(tour: dict) -> list:
    """The tour's steps (with normalized `segments`) plus the automatic wrap-up step."""
    steps = [{**s, "segments": segments(s)} for s in tour["steps"]]
    if tour.get("checks"):
        say = tour.get("wrapup_say") or (
            "That's the whole change. Before you trust it, check these things. "
            + " ".join(f"{i}. {strip_ticks(c)}" for i, c in enumerate(tour["checks"], 1)))
        steps.append({"title": "What to check before trusting it", "file": None, "lines": None,
                      "risk": "summary", "explain": tour.get("summary", ""), "checks": tour["checks"],
                      "say": say, "segments": [{"text": say, "lines": None, "focus": None}]})
    return steps


def strip_ticks(s: str) -> str:
    return s.replace("`", "")
