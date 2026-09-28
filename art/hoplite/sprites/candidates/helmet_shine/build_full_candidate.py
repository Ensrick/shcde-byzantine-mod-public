"""Build a coherent four-track, uninstalled Hoplite helmet-steel candidate.

Runs one hidden, below-normal Blender 4.4 process at a time with two render
threads, matching the approved sprite config. Each stage is isolated below
runtime/preview/out/hoplite_steel42_full.
`--stage rest` etc. makes the long build restartable without rerendering the
other tracks. `--postprocess-only` resumes after a finished source atlas.
No installed game or approved .blend file is written.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
OUT = ROOT / "runtime/preview/out/hoplite_steel42_full"
CONFIG = HERE / "out/configs/sprite_config.steel_42.json"
BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe")
TOOLS = ROOT / "runtime/preview/tools"
FINISH = ROOT / "art/hoplite/sprites/finish_sprites.py"
PACK = TOOLS / "build_preview_assets.py"
DARKEN = HERE.parent / "darker_colour/make_candidate.py"
CHECK_DARK = HERE.parent / "darker_colour/check_candidate.py"
CHECK_REST_8F = TOOLS / "check_hoplite_rest_8f_atlas.py"

MAIN_CORE = ("idle", "walk", "walk_x", "celebrate", "sit", "dig", "death_back", "death_forward")
MAIN_MELEE = ("melee_up", "melee_level", "melee_down")
MAIN_GROUPS = (*MAIN_CORE, *MAIN_MELEE, "death_back_arrow")
STAGES = {
    "alert": {"renderer": TOOLS / "render_hoplite_alert.py", "groups": ("alert_private",),
              "file": "body_pikeman_alert", "max_slot": 239, "frames": 240},
    "rest": {"renderer": TOOLS / "render_hoplite_rest.py", "groups": ("rest_private",),
             "file": "body_pikeman_rest", "max_slot": 255, "frames": 256},
    "dig": {"renderer": TOOLS / "render_hoplite_dig.py", "groups": ("dig_private",),
            "file": "body_pikeman_dig", "max_slot": 119, "frames": 120},
    "main": {"renderer": TOOLS / "render_hoplite_b3.py", "groups": MAIN_GROUPS,
             "file": "body_pikeman", "max_slot": 1177, "frames": 1270},
}


def run(label, args, log=None):
    kwargs = {"cwd": ROOT}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW
    print("START", label, flush=True)
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("w", encoding="utf-8") as output:
            result = subprocess.run(args, stdout=output, stderr=subprocess.STDOUT, **kwargs)
    else:
        result = subprocess.run(args, **kwargs)
    if result.returncode:
        raise RuntimeError(f"{label}: exit {result.returncode}; log={log}")
    print("DONE", label, flush=True)


def blender(stage, renderer, extra=(), label=None):
    root = OUT / stage
    root.mkdir(parents=True, exist_ok=True)
    name = label or stage
    common = [str(BLENDER), "--background", "-t", "2", "--factory-startup",
              "--python-exit-code", "1", "--python", str(renderer), "--"]
    if renderer.name == "render_sprite_sample.py":
        args = ["--base-config", str(CONFIG), "--out", str(root / "raw"), *extra]
    else:
        args = ["--out", str(root), "--base-config", str(CONFIG), *extra]
    run(name, common + args, root / f"{name}.log")


def stage(name, postprocess_only=False):
    spec = STAGES[name]
    if name == "rest" and not postprocess_only:
        raise RuntimeError(
            "rest full rerender is disabled: the eight-facing B4 stance was "
            "rejected. Wait for the planted B5 rest action and route before "
            "building coherent helmet art."
        )
    if name == "main" and not postprocess_only:
        raise RuntimeError(
            "main full rerender is disabled: the installed-look atlas has exactly "
            "24 B4 reach frames and 1,246 B3 frames. Use the audited helmet "
            "border/compositing route to preserve those non-helmet pixels."
        )
    root = OUT / name
    root.mkdir(parents=True, exist_ok=True)
    if not postprocess_only:
        if name == "main":
            blender(name, spec["renderer"], ("--blocks", *MAIN_CORE, "--resume"), "main_core")
            blender(name, TOOLS / "render_hoplite_b4_melee.py",
                    ("--blocks", *MAIN_MELEE, "--resume"), "main_melee")
            blender(name, ROOT / "art/hoplite/actions/b4_arrow/render_sprite_sample.py",
                    ("--blocks", "death_back_arrow", "--resume"), "main_arrow")
        else:
            extra = ("--all-facings",) if name == "rest" else ()
            blender(name, spec["renderer"], (*extra, "--resume"))
        run(f"finish_{name}", [sys.executable, str(FINISH), "--raw", str(root / "raw"),
                               "--out", str(root / "frames"), "--groups", *spec["groups"]],
            root / "finish.log")
        pack = [sys.executable, str(PACK), "--unit", "Hoplite", "--replace", str(root / "frames"),
                "--max-slot", str(spec["max_slot"]), "--preserve-team-colour",
                "--team-mask-strength", "1.0", "--sprite-scale", "0.9",
                "--out", str(root / "units")]
        run(f"pack_{name}", pack, root / "pack.log")
    else:
        assert (root / "units/Hoplite" / spec["file"] / "manifest.json").is_file(), (
            name, "source atlas absent for postprocess-only recovery")
    darker = OUT / f"{name}_darker"
    if darker.exists():
        raise RuntimeError(f"{darker} already exists; choose a fresh stage output before rebuilding")
    run(f"darker_{name}", [sys.executable, str(DARKEN), "--source", str(root),
                           "--out", str(darker), "--file", spec["file"],
                           "--expected-frames", str(spec["frames"])], root / "darker.log")
    run(f"pack_darker_{name}", [sys.executable, str(PACK), "--unit", "Hoplite",
                                  "--replace", str(darker / "frames"),
                                  "--max-slot", str(spec["max_slot"]), "--preserve-team-colour",
                                  "--team-mask-strength", "1.0", "--sprite-scale", "0.9",
                                  "--out", str(darker / "units")], root / "pack_darker.log")
    manifest = darker / "units/Hoplite" / spec["file"] / "manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    assert (data["frames"], data["teamMaskStrength"], data["spriteScale"]) == (spec["frames"], 1.0, 0.9)
    run(f"check_darker_{name}", [sys.executable, str(CHECK_DARK),
                                  "--source", str(root), "--candidate", str(darker),
                                  "--file", spec["file"]], root / "check_darker.log")
    if name == "rest":
        run("check_rest_8f", [sys.executable, str(CHECK_REST_8F),
                               "--root", str(root)], root / "check_rest_8f.log")
    print("ATLAS_READY", name, manifest, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=(*STAGES, "all"), default="all")
    parser.add_argument("--postprocess-only", action="store_true")
    args = parser.parse_args()
    assert BLENDER.is_file(), BLENDER
    assert CONFIG.is_file(), CONFIG
    chosen = STAGES if args.stage == "all" else (args.stage,)
    for name in chosen:
        stage(name, args.postprocess_only)
