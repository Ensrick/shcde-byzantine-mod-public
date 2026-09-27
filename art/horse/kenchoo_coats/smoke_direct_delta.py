"""Temporary native smoke: low-sample direct Bay/coat pairs for colour-delta QA."""

import argparse
import json
import re
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO / "runtime/preview/tools"), str(REPO / "art/hoplite/sprites")]
from apply_coat import apply_coat  # noqa: E402
import render_sprites as rs  # noqa: E402
import unit_cataphract_kenchoo as cat  # noqa: E402

KEY = re.compile(r"^(?P<block>.+)_p(?P<phase>\d+)(?P<alt>x?)_f(?P<facing>[0-7])$")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", default="walk_A_p00_f2")
    ap.add_argument("--samples", type=int, default=16)
    args = ap.parse_args(argv)
    match = KEY.fullmatch(args.key)
    if not match or match["block"] not in cat.BLOCKS or args.samples < 1:
        raise SystemExit("Expected a candidate frame key and positive samples")
    out = HERE / "_work/uv_smoke"
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(cat.BLEND))
    cfg = json.loads((REPO / "art/hoplite/sprites/sprite_config.json").read_text(encoding="utf-8"))
    rs.setup_render(cfg, args.samples)
    rs.setup_lights(cfg, cfg["lighting"]["preset"])
    scene = bpy.context.scene
    scene.render.use_motion_blur = False
    scene.render.use_border = False
    scene.render.dither_intensity = 0.0
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    rs.Camera(cfg)
    pose = cat.Posing()
    pose.pose(match["block"], int(match["phase"]), bool(match["alt"]))
    pose.face(match["block"], int(match["facing"]))
    bpy.context.view_layer.update()
    body = bpy.data.objects["Kenchoo_Body_CC0_Gaits_PROOF"]
    for coat in ("Bay", "Black", "IronGrey", "Chestnut"):
        apply_coat(body, coat)
        path = out / f"{args.key}_{coat}_direct{args.samples}.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        print("KENCHOO_DELTA_SMOKE", coat, path, flush=True)


if __name__ == "__main__":
    main()
