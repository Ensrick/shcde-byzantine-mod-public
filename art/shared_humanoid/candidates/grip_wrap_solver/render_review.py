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
with a 0.35 px pixel filter (Blender's 1.5 px default blurs each sprite pixel
into its neighbours) and enlarged 3x nearest-neighbour into one sheet.

`--compare` tiles labelled sheets from existing PNGs in --review-dir: Sol's
saved close-ups, the first power grip's (review/power_grip_*) and this
label's, as columns with rows front / finger side / wrist side; and the 3x
sprite sheets of `approved`, `current_power_grip` and this label, top to bottom,
when those labels have been rendered there with --sprites-only.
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
parser.add_argument("--closeups-only", action="store_true")
parser.add_argument("--compare", action="store_true")
parser.add_argument("--columns", nargs="+", default=None, metavar="TITLE=PREFIX",
                    help="compare: close-up columns instead of Sol / current / this label; PREFIX is a rendered "
                         "label's path without _<view>.png (a _clipped finger side is used when it exists)")
parser.add_argument("--compare-name", default=None, help="compare: file name of the --columns sheet")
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
    # With the forearm level, the fist sits behind the left forearm as seen from the finger side:
    # the same camera, clipped 5 mm short of the nearest hand skin like the top view.
    side_location, side_rotation = look((2, 0, 0.16))
    side_view = (target - side_location).normalized()
    nearest_side = float(((co[hand_ids] - np.array(side_location)) @ np.array(side_view)).min())
    paths.append(shot(folder / name.format("finger_side_clipped"), side_location, side_rotation,
                      hide_shield=True, clip_start=nearest_side - 0.005))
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


GLYPHS = {  # 5 x 7 capitals for sheet labels, rows top to bottom
    "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "R": "11110 10001 10001 11110 10100 10010 10001", "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100", "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100", "W": "10001 10001 10001 10101 10101 10101 01010",
    "A": "01110 10001 10001 11111 10001 10001 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "H": "10001 10001 10001 11111 10001 10001 10001", "I": "01110 00100 00100 00100 00100 00100 01110",
    "F": "11111 10000 10000 11110 10000 10000 10000", "M": "10001 11011 10101 10101 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110", "G": "01110 10001 10000 10111 10001 10001 01111",
    "J": "00111 00010 00010 00010 00010 10010 01100", "K": "10001 10010 10100 11000 10100 10010 10001",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    "-": "00000 00000 00000 11111 00000 00000 00000", ".": "00000 00000 00000 00000 00000 01100 01100",
    "/": "00001 00010 00010 00100 01000 01000 10000", ":": "00000 01100 01100 00000 01100 01100 00000",
    "'": "00100 00100 01000 00000 00000 00000 00000", "(": "00010 00100 01000 01000 01000 00100 00010",
    ")": "01000 00100 00010 00010 00010 00100 01000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def label_bar(text, width, scale=4, height=44):
    """RGBA rows (bottom-up, as Blender stores pixels) of dark bar with white capitals."""
    bar = np.empty((height, width, 4), dtype=np.float32)
    bar[:] = (0.12, 0.12, 0.12, 1.0)
    x = 12
    top = (height - 7 * scale) // 2
    for char in text.upper():
        for r, row in enumerate(GLYPHS[char].split()):
            for c, bit in enumerate(row):
                if bit == "1":
                    y0 = height - top - (r + 1) * scale
                    bar[y0:y0 + scale, x + c * scale:x + (c + 1) * scale] = (1.0, 1.0, 1.0, 1.0)
        x += 6 * scale
    return bar


def load_rgba(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    w, h = image.size
    pixels = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(h, w, 4)


def save_rgba(sheet, out_path):
    out = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0], alpha=True)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw, out.file_format = str(out_path), "PNG"
    out.save()
    bpy.data.images.remove(out)
    print("SHEET", out_path)


def captioned(path, caption):
    tile = load_rgba(path)
    if caption:
        bar = label_bar(caption, tile.shape[1], scale=3, height=32)
        tile[:bar.shape[0]] = bar  # along the bottom edge (Blender rows are bottom-up)
    return tile


def labelled_columns(columns, rows, out_path, gap=8):
    """columns: [(label, [(path, caption or None) per row])]; one labelled column per entry,
    same-size tiles."""
    tiles = [[captioned(path, caption) for path, caption in entries] for _, entries in columns]
    th, tw = tiles[0][0].shape[:2]
    blank = np.ones((th * rows + gap * (rows - 1), gap, 4), dtype=np.float32)
    parts = []
    for (label, _), column in zip(columns, tiles):
        stack = []
        for index, tile in enumerate(column):
            stack.append(tile)
            if index < rows - 1:
                stack.append(np.ones((gap, tw, 4), dtype=np.float32))
        body = np.concatenate(stack[::-1], axis=0)  # Blender rows are bottom-up
        parts.append(np.concatenate([body, label_bar(label, tw)], axis=0))
        parts.append(np.concatenate([blank, np.ones((44, gap, 4), dtype=np.float32)], axis=0))
    save_rgba(np.concatenate(parts[:-1], axis=1), out_path)


def labelled_rows(entries, out_path, gap=8):
    """entries: [(label, path)]; each image under its own label bar, stacked top to bottom."""
    parts = []
    for label, path in entries:
        image = load_rgba(path)
        parts.append(np.concatenate([image, label_bar(label, image.shape[1])], axis=0))
        parts.append(np.ones((gap, image.shape[1], 4), dtype=np.float32))
    save_rgba(np.concatenate(parts[:-1][::-1], axis=0), out_path)


def sprites():
    (REVIEW / "sprites").mkdir(exist_ok=True)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = SPRITE_H * SPRITE_M_PER_PX
    scene.render.resolution_x, scene.render.resolution_y = SPRITE_W, SPRITE_H
    scene.render.film_transparent = False
    scene.render.filter_size = 0.35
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
    """Labelled sheets: close-up columns Sol / current / this label (rows front, finger side,
    wrist side), and the approved / current / this label sprite sheets top to bottom."""
    sol = HERE.parent / "grip_pose_search" / "review"
    current = HERE / "review"
    views = ("front", "finger_side", "wrist_side")

    def own(prefix, view):  # where the left forearm hides a raised fist, the view clipped in front of the fist
        clipped = Path(f"{prefix}_{view}_clipped.png")
        return (clipped, "left arm clipped") if clipped.is_file() else (Path(f"{prefix}_{view}.png"), None)

    if args.columns:
        columns = [(title, [own(prefix, view) for view in views])
                   for title, prefix in (entry.split("=", 1) for entry in args.columns)]
        labelled_columns(columns, len(views), REVIEW / (args.compare_name or f"compare_closeups_{label}_columns.png"))
        return
    labelled_columns([("Sol", [(sol / f"grip_{view}.png", None) for view in views]),
                      ("current", [(current / f"power_grip_{view}.png", None) for view in views]),
                      ("new", [own(REVIEW / label, view) for view in views])],
                     len(views), REVIEW / f"compare_closeups_sol_current_{label}.png")
    sheets = [("approved", REVIEW / "approved_sprites_8_facings_3x.png"),
              ("current", REVIEW / "current_power_grip_sprites_8_facings_3x.png"),
              ("new", REVIEW / f"{label}_sprites_8_facings_3x.png")]
    labelled_rows([(name, path) for name, path in sheets if path.is_file()],
                  REVIEW / f"compare_sprites_approved_current_{label}.png")


if args.compare:
    compare()
else:
    if not args.sprites_only:
        close_ups(REVIEW, "", 0.38)
        close_ups(REVIEW / "closeups_tight", "_tight", 0.24)
    if not args.closeups_only:
        sprites()
