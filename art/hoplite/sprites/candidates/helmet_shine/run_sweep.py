"""Headless eight-facing material sweep; run only when other renders are idle.

This is a small review sample, not an atlas replacement. It renders the
installed B4 alert pose with the approved team-colour model/camera/light rig.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe")
RENDER = ROOT / "runtime/preview/tools/render_hoplite_alert.py"
FINISH = ROOT / "art/hoplite/sprites/finish_sprites.py"


def run(args, log=None):
    opts = {}
    if os.name == "nt":
        opts["creationflags"] = subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW
    if log:
        with log.open("w", encoding="utf-8") as output:
            result = subprocess.run(args, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, **opts)
    else:
        result = subprocess.run(args, cwd=ROOT, **opts)
    if result.returncode:
        raise RuntimeError(f"failed {result.returncode}: {args}; log={log}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--variants", nargs="+", default=["baseline", "steel_24", "steel_30", "steel_42"])
    args = parser.parse_args()
    if not BLENDER.is_file():
        raise SystemExit(f"missing Blender: {BLENDER}")
    run([sys.executable, str(HERE / "make_sweep_config.py")])
    for name in args.variants:
        root = HERE / "out" / name
        root.mkdir(parents=True, exist_ok=True)
        keys = [f"alert_private_p01_f{face}" for face in range(8)]
        run([str(BLENDER), "--background", "-t", "2", "--factory-startup",
             "--python-exit-code", "1", "--python", str(RENDER), "--",
             "--out", str(root), "--base-config", str(HERE / "out/configs" / f"sprite_config.{name}.json"),
             "--keys", *keys], root / "render.log")
        run([sys.executable, str(FINISH), "--raw", str(root / "raw"),
             "--out", str(root / "frames"), "--groups", "alert_private"], root / "finish.log")
        print(name, root, flush=True)
    run([sys.executable, str(HERE / "make_sweep_preview.py")])
