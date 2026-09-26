"""Headless, below-normal-priority build of the two helmet review sprite samples."""

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPRITES = HERE.parents[1]
BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe")


def run(cmd, log):
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = (subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
    with log.open("w", encoding="utf-8") as output:
        code = subprocess.call(cmd, cwd=HERE.parents[4], stdout=output, stderr=subprocess.STDOUT, **kwargs)
    if code:
        raise RuntimeError(f"{cmd[0]} failed with exit {code}; see {log}")


if not BLENDER.is_file():
    raise SystemExit(f"Blender 4.4 missing: {BLENDER}")
subprocess.run([sys.executable, str(HERE / "make_config.py")], check=True)
for name in ("baseline", "candidate"):
    raw = HERE / "out" / name / "raw"
    frames = HERE / "out" / name / "frames"
    run([
        str(BLENDER), "--background", "-t", "2", "--factory-startup",
        "--python-exit-code", "1", "--python", str(HERE / "render_candidate.py"),
        "--", "--config", str(HERE / f"sprite_config.{name}.json"),
        "--out", str(raw), "--lighting-test", "--test-presets", "hoplite-b",
    ], HERE / f"{name}.log")
    subprocess.run([
        sys.executable, str(SPRITES / "finish_sprites.py"), "--raw", str(raw),
        "--out", str(frames), "--groups", "lighting/hoplite-b",
    ], check=True)
subprocess.run([sys.executable, str(HERE / "make_preview.py")], check=True)
