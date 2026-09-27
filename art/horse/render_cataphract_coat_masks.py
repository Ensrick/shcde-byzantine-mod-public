"""Render horse-material IDs at the exact Cataphract sprite camera and pose.

This is a cheap Workbench pass over the existing Cataphract frame planner. Run
deathA/deathB in a separate Blender process from the other blocks, as the
Cataphract stage requires. It never edits or saves the source .blend.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
PREVIEW = REPO / "runtime" / "preview" / "tools"
SPRITES = REPO / "art" / "hoplite" / "sprites"
sys.path[:0] = [str(HERE), str(PREVIEW), str(SPRITES)]
import coat_mask  # noqa: E402
import render_sprites as rs  # noqa: E402
import unit_cataphract as cat  # noqa: E402


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--blocks", nargs="+", required=True, choices=cat.BLOCKS)
    parser.add_argument("--keys", nargs="*")
    parser.add_argument("--out", type=Path, default=REPO / "runtime" / "preview" / "out" / "cataphract" / "coat_masks")
    parser.add_argument("--resume", action="store_true")
    return parser.parse_args(argv)


def main():
    args = parse()
    cfg = json.loads((SPRITES / "sprite_config.json").read_text(encoding="utf-8"))
    rs.setup_render(cfg, 1)
    camera = rs.Camera(cfg)
    pose = cat.Posing()
    made = False
    for block in args.blocks:
        records = []
        output = args.out / block
        output.mkdir(parents=True, exist_ok=True)
        for phase, facing, alt, slot in cat.frames(block):
            key = f"{block}_p{phase:02d}{'x' if alt else ''}_f{facing}"
            if args.keys and key not in args.keys:
                continue
            target = output / (key + "_coat_m.png")
            if args.resume and target.is_file():
                continue
            pose.pose(block, phase, alt)
            pose.face(block, facing)
            bpy.context.view_layer.update()
            if not made:
                report = coat_mask.prepare_scene()
                made = True
                print("## Cataphract coat polygons", report, flush=True)
            coat_mask.blacken_late_materials()
            bpy.context.scene.render.filepath = str(target)
            bpy.ops.render.render(write_still=True)
            records.append((slot, alt, str(target)))
        print("## coat mask", block, len(records), "rendered; camera", camera.info(), flush=True)


if __name__ == "__main__":
    main()
