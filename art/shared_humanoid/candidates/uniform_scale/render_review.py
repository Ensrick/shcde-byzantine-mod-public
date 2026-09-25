"""Render the review panels for one file with identical cameras, lights and settings.

  blender --background -t 2 --factory-startup --python-exit-code 1 <file> \
      --python <this folder>/render_review.py -- --tag old|new|literal

old = the approved spearman (Sol's V2 walk appended in memory; never saved), new = the candidate,
literal = out/..._LITERAL.blend. Writes review/_panels/<tag>/*.png and panels_<tag>.json with the
spear length measured at each panel's frame. compose_review.py (system Python + Pillow) builds the
sheets in review/.
"""

import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import us_lib as us  # noqa: E402
from us_lib import gk, log  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TAG = ARGS[ARGS.index("--tag") + 1]
FILES = {"old": us.APPROVED, "new": us.CANDIDATE, "literal": us.variant_blend("literal")}
assert Path(bpy.data.filepath).resolve() == FILES[TAG].resolve(), bpy.data.filepath
OUT = us.HERE / "review" / "_panels" / TAG
OUT.mkdir(parents=True, exist_ok=True)

FRONT, SIDE = (0.0, 1.0, 0.0), (-1.0, 0.0, 0.0)          # from -Y (his front); from +X (his left)
RIGHT_LOW = (1.0, 0.0, -math.tan(math.radians(8)))         # from -X (his right, spear side), 8 deg down
THREE_Q = (2.7, 5.0, -0.85)                                # the approved builder's review view
GAME = (0.0, math.cos(math.radians(30)), -math.sin(math.radians(30)))  # 30 deg down, from -Y
SPRITE_PX_PER_M = 62.0                                     # about 90 px for the standing figure
SHOTS = [
    # name, action or None, frame, direction, target, ortho, resolution
    ("standing_front", None, None, FRONT, (0.0, 0.0, 0.93), 2.10, (700, 900)),
    ("standing_side", None, None, SIDE, (0.0, 0.0, 0.93), 2.10, (700, 900)),
    ("standing_front_full", None, None, FRONT, (0.0, 0.0, 1.45), 3.20, (600, 900)),
] + [
    (f"thrust_f{f:02d}", "Byzantine_Spear_Underarm_Thrust", f, THREE_Q, (-0.35, -0.55, 0.95), 3.40, (1000, 760))
    for f in (12, 17, 21)
] + [
    (f"arm_close_thrust_f{f:02d}", "Byzantine_Spear_Underarm_Thrust", f, THREE_Q, (-0.30, -0.20, 1.22), 0.95, (800, 800))
    for f in (17,)
] + [
    (f"walk_f{f:02d}", "Byzantine_Walk_Carry", f, RIGHT_LOW, (0.0, -0.05, 0.90), 2.15, (620, 900))
    for f in (0, 8, 16, 24)
] + [
    (f"walkv2_f{f:02d}", us.V2_ACTION, f, RIGHT_LOW, (0.0, -0.05, 0.90), 2.15, (620, 900))
    for f in (0, 8, 16, 24)
]
SPRITES = [("idle_f16", "Byzantine_Spear_Guard_Idle", 16), ("thrust_f17", "Byzantine_Spear_Underarm_Thrust", 17)]


def main():
    scene = bpy.context.scene
    O = bpy.data.objects
    rig = O[us.RIG]
    height = O[us.HEIGHT]
    ground = O["Ground"]
    spear = O[us.SPEAR]
    if TAG == "old":
        us.append_v2_action(rig)
    assert rig.animation_data is None or rig.animation_data.action is None
    standing = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    ends = us.prop_axes_pairs(spear)["z"]
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 24
    scene.render.image_settings.compression = 15
    cam = gk.ensure_camera("US_Review_Camera")
    info = {"tag": TAG, "file": us.rel(bpy.data.filepath), "panels": {}}

    def pose(action, frame):
        us.restore_standing(rig, standing)
        if action:
            us.play(rig, bpy.data.actions[action], frame)
        bpy.context.view_layer.update()

    def measure(name, action, frame, extra=None):
        v = spear.data.vertices
        butt, tip = spear.matrix_world @ v[ends[0]].co, spear.matrix_world @ v[ends[1]].co
        info["panels"][name] = {"action": action, "frame": frame, "spear_length_m": round((tip - butt).length, 4),
                                "spear_tip_m": [round(x, 4) for x in tip], **(extra or {})}

    for name, action, frame, direction, target, ortho, res in SHOTS:
        pose(action, frame)
        scene.render.film_transparent = False
        ground.hide_render = False
        gk.aim_camera(cam, target, direction, ortho)
        gk.render_png(cam, OUT / f"{name}.png", res)
        measure(name, action, frame)
        log("rendered", name)
    # Game camera: the whole character hierarchy turns about Z in 45 deg steps; lights stay fixed.
    ground.hide_render = True
    scene.render.film_transparent = True
    size = 280
    gk.aim_camera(cam, (0.0, 0.0, 1.05), GAME, size / SPRITE_PX_PER_M)
    base_rotation = height.rotation_euler.copy()
    for name, action, frame in SPRITES:
        pose(action, frame)
        for k in range(8):
            height.rotation_euler = (base_rotation.x, base_rotation.y, base_rotation.z + math.radians(45 * k))
            bpy.context.view_layer.update()
            gk.render_png(cam, OUT / f"sprite_{name}_d{k}.png", (size, size))
            measure(f"sprite_{name}_d{k}", action, frame, {"facing_deg": 45 * k})
        height.rotation_euler = base_rotation
        bpy.context.view_layer.update()
        log("rendered sprites", name)
    us.restore_standing(rig, standing)
    info["settings"] = {"engine": scene.render.engine, "samples": scene.eevee.taa_render_samples,
                        "view_transform": scene.view_settings.view_transform,
                        "lights": sorted(o.name for o in O if o.type == "LIGHT"),
                        "sprite_px_per_m": SPRITE_PX_PER_M, "sprite_canvas_px": size}
    us.write_json(us.HERE / "review" / "_panels" / f"panels_{TAG}.json", info)
    log("panels written", OUT)


main()
