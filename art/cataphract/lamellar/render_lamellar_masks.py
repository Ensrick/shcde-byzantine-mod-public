"""Render exact Cataphract lamellar material IDs for the sprite compositor.

Run each movement block in one process and deathA/deathB in another, matching
the Cataphract frame planner. Supports the production and Kenchoo candidate
unit modules without changing either atlas.
"""

import argparse
import hashlib
import importlib
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PREVIEW = REPO / "runtime" / "preview" / "tools"
SPRITES = REPO / "art" / "hoplite" / "sprites"
sys.path[:0] = [str(HERE), str(PREVIEW), str(SPRITES)]
import material_mask  # noqa: E402
import render_sprites as rs  # noqa: E402


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--unit-module", default="unit_cataphract",
                        choices=("unit_cataphract", "unit_cataphract_kenchoo"))
    parser.add_argument("--blocks", nargs="+", required=True)
    parser.add_argument("--keys", nargs="*")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--raw", type=Path, required=True,
                        help="matching raw root, used to seal each block's frames.json")
    return parser.parse_args(argv)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def recipe_sha(path):
    """Hash script text as LF, independent of Git's Windows checkout endings."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest().upper()


def main():
    args = parse()
    args.out = args.out.resolve()
    args.raw = args.raw.resolve()
    cat = importlib.import_module(args.unit_module)
    unknown = set(args.blocks) - set(cat.BLOCKS)
    if unknown:
        raise SystemExit(f"unknown blocks: {sorted(unknown)}")
    cfg = json.loads((SPRITES / "sprite_config.json").read_text(encoding="utf-8"))
    rs.setup_render(cfg, 1)
    camera = rs.Camera(cfg)
    pose = cat.Posing()
    prepared = False
    for block in args.blocks:
        raw_json = args.raw / block / "frames.json"
        raw = json.loads(raw_json.read_text(encoding="utf-8"))
        assert raw["group"] == block and raw["unit"] == cat.UNIT, (block, raw["unit"], cat.UNIT)
        output = args.out / block
        output.mkdir(parents=True, exist_ok=True)
        records = []
        for phase, facing, alt, slot in cat.frames(block):
            key = f"{block}_p{phase:02d}{'x' if alt else ''}_f{facing}"
            if args.keys and key not in args.keys:
                continue
            target = output / (key + "_lamellar_m.png")
            pose.pose(block, phase, alt)
            pose.face(block, facing)
            bpy.context.view_layer.update()
            if not prepared:
                report = material_mask.prepare_scene()
                prepared = True
                print("## Cataphract lamellar polygons", report, flush=True)
            material_mask.blacken_late_materials()
            bpy.context.scene.render.filepath = str(target)
            bpy.ops.render.render(write_still=True)
            records.append((slot, int(alt), key))
        if not args.keys:
            assert len(records) == len(raw["frames"]), (block, len(records), len(raw["frames"]))
            index = {"schema": "cataphract_lamellar_masks/1", "unit": cat.UNIT,
                     "block": block, "sourceFramesSha256": sha(raw_json),
                     "materialIdPassSha256": recipe_sha(HERE / "material_mask.py"),
                     "maskRendererSha256": recipe_sha(Path(__file__).resolve()),
                     "ids": list(material_mask.IDS), "frames": len(records),
                     "size": [cfg["canvas"]["width"], cfg["canvas"]["height"]]}
            (output / "mask_manifest.json").write_text(json.dumps(index, indent=1) + "\n", encoding="utf-8")
        print("## lamellar mask", block, len(records), "rendered; camera", camera.info(), flush=True)


if __name__ == "__main__":
    main()
