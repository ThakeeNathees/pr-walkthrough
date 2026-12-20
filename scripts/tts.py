#!/usr/bin/env python3
"""Render one narration file per sentence into <work folder>/dist/audio/.

Engine: Kokoro (https://github.com/thewh1teagle/kokoro-onnx), offline, CPU is fine.
  pip install kokoro-onnx soundfile
  Model files: kokoro-v1.0.onnx and voices-v1.0.bin. Point PRW_KOKORO_DIR at the folder
  holding them (default ~/.cache/pr-walkthrough/kokoro). With --download they are
  fetched there (~350 MB) if missing.

Settings (env): PRW_VOICE (default am_michael), PRW_SPEED (default 1.0).
If Kokoro is not available this exits 0 after a message, unless --required is given;
the page then falls back to the browser's built-in voice.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

from common import cache_root, full_steps, load_json, work_dir

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ("kokoro-v1.0.onnx", "voices-v1.0.bin")


def skip(msg, required):
    print(("error: " if required else "tts skipped: ") + msg)
    sys.exit(1 if required else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--required", action="store_true", help="fail instead of skipping")
    ap.add_argument("--download", action="store_true", help="download model files if missing")
    a = ap.parse_args()

    voice = os.environ.get("PRW_VOICE", "am_michael")
    speed = float(os.environ.get("PRW_SPEED", "1.0"))
    mdir = Path(os.environ.get("PRW_KOKORO_DIR", Path.home() / ".cache/pr-walkthrough/kokoro")).expanduser()

    missing = [f for f in FILES if not (mdir / f).exists()]
    if missing and a.download:  # first-time setup: works before any tour exists
        mdir.mkdir(parents=True, exist_ok=True)
        for f in missing:
            print(f"downloading {f} …")
            partial = mdir / (f + ".part")  # an interrupted download must not look complete
            urllib.request.urlretrieve(MODEL_URL + f, partial)
            partial.replace(mdir / f)
        missing = []

    wd = work_dir()
    if a.download and not (wd / "tour.json").exists():
        print(f"model files ready in {mdir}; no tour yet, so nothing to narrate")
        return
    steps = full_steps(load_json(wd / "tour.json", "tour"))

    try:
        import soundfile as sf
        from kokoro_onnx import Kokoro
    except ImportError:
        skip("kokoro-onnx / soundfile not installed (pip install kokoro-onnx soundfile)", a.required)

    if missing:
        skip(f"model files missing in {mdir}: {', '.join(missing)} (set PRW_KOKORO_DIR or pass --download)",
             a.required)

    out = wd / "dist" / "audio"
    shutil.rmtree(out, ignore_errors=True)  # never leave audio from an older tour behind
    out.mkdir(parents=True, exist_ok=True)
    cache = cache_root() / "audio"   # shared by every repo: same text + voice = same file
    cache.mkdir(parents=True, exist_ok=True)
    ffmpeg = shutil.which("ffmpeg")
    ext = "mp3" if ffmpeg else "wav"
    kokoro = Kokoro(str(mdir / FILES[0]), str(mdir / FILES[1]))

    manifest = []
    for i, s in enumerate(steps, 1):
        files = []
        for j, seg in enumerate(s["segments"], 1):
            text = seg["text"]
            key = hashlib.sha256(f"{voice}|{speed}|{text}".encode()).hexdigest()[:16]
            cached = cache / f"{key}.{ext}"
            if not cached.exists():  # unchanged narration is reused between runs
                samples, rate = kokoro.create(text, voice=voice, speed=speed, lang="en-us")
                wav = cache / f"{key}.wav"
                sf.write(wav, samples, rate)
                if ffmpeg:
                    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1",
                                    "-b:a", "64k", str(cached)], check=True)
                    wav.unlink()
                print(f"step {i}.{j}: {len(samples) / rate:.1f}s")
            else:
                print(f"step {i}.{j}: unchanged, reused")
            name = f"step-{i}-{j}.{ext}"
            shutil.copy(cached, out / name)
            files.append(f"audio/{name}")
        manifest.append(files)
    (out / "manifest.json").write_text(json.dumps({"voice": voice, "files": manifest}))
    print(f"wrote {sum(map(len, manifest))} files for {len(manifest)} steps to {out}")


if __name__ == "__main__":
    main()
