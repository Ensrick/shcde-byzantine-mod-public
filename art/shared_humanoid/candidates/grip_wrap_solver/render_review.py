"""Render grip close-ups and the eight game-size facings from a saved grip blend.

From the repo root:

    blender --background -t 2 --factory-startup --python-exit-code 1 <blend> \
        --python art/shared_humanoid/candidates/grip_wrap_solver/render_review.py -- <label> \
        [--sprites-only] [--compare] [--review-dir DIR] [--rig NAME --arms NAME --spear NAME --side r]

Object names come from a solve_report.json beside the blend when there is
one, otherwise from the options (defaults: the shared spearman's names).

Close-ups copy Sol's grip_pose_search framing (640 px, orthographic 0.38 m,
front / finger side / wrist side offsets), plus a top view clipped just above
the fist, a palm-side view along the palm normal and the same palm view with the
spear hidden. The same six views are also rendered tighter (0.24 m) under
closeups_tight/. The top camera leans 12 degrees toward the front: straight
down a clipped vertical prism Blender shows only its hollow inside and the
metal butt. Views marked "shield hidden" hide every object with Shield in its
name, including the forearm band and rivets that are not parented to it.
Sprites: 30 degrees above the ground, camera from -Y turned in 45-degree steps,
0.01775 m per pixel (the playbook walk pilot's scale), rendered at native size
and enlarged 3x nearest-neighbour into one sheet.

`--compare` tiles before/after sheets from existing PNGs: Sol's saved
close-ups against these, and both sprite sheets.
"""

import argparse
import json
import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
sys.path.insert(0, str(ART / "tools"))
import grip_enclosure as ge  # noqa: E402

parser = argparse.ArgumentParser(prog="render_review.py")
parser.add_argument("label")
parser.add_argument("--sprites-only", action="store_true")
parser.add_argument("--compare", action="store_true")
parser.add_argument("--review-dir", default=str(HERE / "review"))
parser.add_argument("--rig", default="Shared_Humanoid_CC0_Rig")
parser.add_argument("--arms", default="Male_Peasant_Arms")
parser.add_argument("--spear", default="Byzantine_Right_Hand_Spear")
parser.add_argument("--side", default="r", choices=("r", "l"))
parser.add_argument("--frame", type=int, default=16)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
solve_report = Path(bpy.data.filepath).resolve().with_name("solve_report.json")
if solve_report.is_file():
    base = json.loads(solve_report.read_text(encoding="utf8"))["base"]
    args.rig, args.arms, args.spear = (base["objects"][k] for k in ("rig", "arms", "spear"))
    args.side, args.frame = base["objects"]["side"], base["frame"]
label = args.label
REVIEW = Path(args.review_dir)
REVIEW.mkdir(parents=True, exist_ok=True)
SPRITE_M_PER_PX = 2.13 / 120
SPRITE_W, SPRITE_H = 112, 160
ENLARGE = 3

scene = bpy.context.scene
scene.frame_set(args.frame)
rig = bpy.data.objects[args.rig]
arms = bpy.data.objects[args.arms]
spear = bpy.data.objects[args.spear]
shield_parts = [o for o in bpy.data.objects if "Shield" in o.name]
camera = scene.camera
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
target = spear.matrix_world @ Vector((0, 0, spear["grip_height_from_butt_m"]))


def shot(path, location, rotation, *, hide_shield=False, hide_spear=False, clip_start=0.1):
    for part in shield_parts:
        part.hide_render = hide_shield
    spear.hide_render = hide_spear
    camera.location = location
    camera.rotation_euler = rotation
    camera.data.clip_start = clip_start
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("RENDER", path)
    return str(path)


def look(offset):
    location = target + Vector(offset)
    return location, (target - location).to_track_quat("-Z", "Y").to_euler()


def close_ups(folder, suffix, ortho_scale):
    folder.mkdir(parents=True, exist_ok=True)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = ortho_scale
    scene.render.resolution_x = scene.render.resolution_y = 640
    palm = ge.hand_world_frame(rig, args.side)["palm"]
    co, _ = ge.world_mesh(arms)
    regions = ge.region_indices(ge.dominant_groups(arms), args.side)
    hand_ids = np.concatenate([regions["palm"]] + [regions[(d, s)] for d in ge.DIGITS for s in (1, 2, 3)])
    palm_offset = tuple(palm * 2.0 + Vector((0, 0, -0.16)))
    top_offset = Vector((0, -sin(radians(12)), cos(radians(12)))) * 2.0
    top_location, top_rotation = look(tuple(top_offset))
    view = -top_offset.normalized()
    nearest_hand = float(((co[hand_ids] - np.array(top_location)) @ np.array(view)).min())
    name = f"{label}_{{}}{suffix}.png"
    paths = [
        shot(folder / name.format("front"), *look((0, -2, 0.20))),
        shot(folder / name.format("finger_side"), *look((2, 0, 0.16)), hide_shield=True),
        shot(folder / name.format("wrist_side"), *look((-2, 0, 0.16))),
        shot(folder / name.format("top"), top_location, top_rotation, clip_start=nearest_hand - 0.005),
        shot(folder / name.format("palm_side"), *look(palm_offset), hide_shield=True),
        shot(folder / name.format("palm_side_spear_hidden"), *look(palm_offset), hide_shield=True,
             hide_spear=True),
    ]
    for part in shield_parts:
        part.hide_render = False
    spear.hide_render = False
    camera.data.clip_start = 0.1
    return paths


def enlarge_sheet(paths, cols, out_path, factor):
    """Tile PNGs enlarged by `factor` with nearest-neighbour sampling (bpy + numpy only)."""
    tiles = []
    for path in paths:
        image = bpy.data.images.load(path, check_existing=False)
        w, h = image.size
        pixels = np.empty(w * h * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        bpy.data.images.remove(image)
        tile = pixels.reshape(h, w, 4)
        tiles.append(np.repeat(np.repeat(tile, factor, axis=0), factor, axis=1))
    th, tw = tiles[0].shape[:2]
    rows = -(-len(tiles) // cols)
    sheet = np.ones((rows * th, cols * tw, 4), dtype=np.float32)
    for index, tile in enumerate(tiles):
        r, c = divmod(index, cols)
        sheet[(rows - 1 - r) * th:(rows - r) * th, c * tw:(c + 1) * tw] = tile
    out = bpy.data.images.new("sheet", cols * tw, rows * th, alpha=True)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw, out.file_format = str(out_path), "PNG"
    out.save()
    bpy.data.images.remove(out)
    print("SHEET", out_path)


def sprites():
    (REVIEW / "sprites").mkdir(exist_ok=True)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = SPRITE_H * SPRITE_M_PER_PX
    scene.render.resolution_x, scene.render.resolution_y = SPRITE_W, SPRITE_H
    scene.render.film_transparent = False
    aim = Vector((0.0, 0.0, 1.30))
    paths = []
    for facing in range(8):
        yaw = radians(facing * 45)
        location = aim + Vector((sin(yaw) * 4.5, -cos(yaw) * 4.5, 2.60))  # 30 degrees above the ground
        rotation = (aim - location).to_track_quat("-Z", "Y").to_euler()
        paths.append(shot(REVIEW / "sprites" / f"{label}_facing{facing}.png", location, rotation))
    enlarge_sheet(paths, 4, REVIEW / f"{label}_sprites_8_facings_3x.png", ENLARGE)
    enlarge_sheet(paths, 8, REVIEW / "sprites" / f"{label}_sprites_8_facings_native.png", 1)


def compare():
    """Before/after sheets: rows front, finger side, wrist side; columns Sol's candidate, this one."""
    sol = HERE.parent / "grip_pose_search" / "review"
    paths = []
    for view in ("front", "finger_side", "wrist_side"):
        paths += [str(sol / f"grip_{view}.png"), str(REVIEW / f"{label}_{view}.png")]
    enlarge_sheet(paths, 2, REVIEW / f"compare_closeups_sol_left_{label}_right.png", 1)
    enlarge_sheet([str(REVIEW / "sol_aligned_knuckles_sprites_8_facings_3x.png"),
                   str(REVIEW / f"{label}_sprites_8_facings_3x.png")], 1,
                  REVIEW / f"compare_sprites_sol_top_{label}_bottom.png", 1)


if args.compare:
    compare()
else:
    if not args.sprites_only:
        close_ups(REVIEW, "", 0.38)
        close_ups(REVIEW / "closeups_tight", "_tight", 0.24)
    sprites()
