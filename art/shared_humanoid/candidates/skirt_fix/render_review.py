"""Render the before/after review panels (Blender 4.4, headless, Workbench like the B1 sheets).

  blender --background -t 2 --factory-startup --python-exit-code 1 <blend> \
      --python <this folder>/render_review.py -- --tag before|after

before = the base (uniform-scale candidate); after = Byzantine_Spearman_SkirtFix_CANDIDATE.blend, where
each pose is solved with skirt_rig.solve (the same as its baked keys). Spear and shield are hidden in
both. Views, as in art/hoplite/actions/b1_common.py:
  3q  three-quarter, 180 px/m, whole body, ground shown;
  3qc three-quarter close-up of the hips, 300 px/m;
  g1, g3 game camera (orthographic, 30 deg down), 60 px/m at true size, native facings 1 and 3.
Framing comes from the body without the skirt, so both tags get identical cameras. Writes
review/_panels/<tag>/<state>_<view>_<i>.png and review/_panels/<tag>/panels.json.
"""

import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Vector  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sf_lib as sf  # noqa: E402
import skirt_rig as sr  # noqa: E402

ARGS = sf.script_args()
TAG = ARGS[ARGS.index("--tag") + 1]
PPM = {"3q": 180.0, "3qc": 300.0, "g1": 60.0, "g3": 60.0}
GAME_DIR = (0.0, math.cos(math.radians(30)), -math.sin(math.radians(30)))
THREE_Q_DIR = (2.7, 5.0, -0.85)
# state -> (frame indices, views)
PLAN = {
    "death_back_phases": (list(range(24)), ("3q", "3qc", "g1", "g3")),
    "sit_loop": (list(range(12)) + [15, 19, 23, 27, 31], ("3q", "3qc", "g1", "g3")),
    "walk_phases": (list(range(16)), ("3q", "3qc", "g1", "g3")),
    "death_forward_phases": (list(range(24)), ("3q", "g1", "g3")),
    "idle_phases": ([0, 7, 14, 21, 29], ("3q", "g1", "g3")),
    "melee": (list(range(8)), ("3q", "g1", "g3")),
    "dig_phases": (list(range(15)), ("3q", "g1", "g3")),
    "celebrate_phases": (list(range(8)), ("3q", "g1", "g3")),
}


def facing_turn(native):
    return math.radians((3 - native) * 45)


def setup_render(scene):
    r = scene.render
    r.engine = "BLENDER_WORKBENCH"
    r.film_transparent = True
    scene.display.render_aa = "8"
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "TEXTURE"
    sh.show_shadows = sh.show_cavity = sh.show_object_outline = sh.show_specular_highlight = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"


def framing_points(rig, body, keep_mask):
    pts = []
    for o in sf.solid_meshes(rig):
        co = sf.world_co(o)
        pts.append(co[keep_mask] if o.name == sf.BODY else co)
    return np.vstack(pts)


def main():
    scene = bpy.context.scene
    O = bpy.data.objects
    rig, body = O[sf.RIG], O[sf.BODY]
    turntable, ground = O[sf.HEIGHT], O.get("Ground")
    installed = any(b.name.startswith(sr.PREFIX) for b in rig.data.bones)
    assert installed == (TAG != "before"), (TAG, installed)
    sf.hide_props()
    setup_render(scene)
    poses, _meta = sf.load_poses()
    names = next(iter(poses.values()))[0]
    keep = np.ones(len(body.data.vertices), dtype=bool)
    keep[sr.skirt_vertices(body)] = False
    out_dir = sf.PANELS / TAG
    out_dir.mkdir(parents=True, exist_ok=True)
    cam = sf.gk.ensure_camera("SF_Review_Camera")
    manifest = {"tag": TAG, "file": sf.rel(bpy.data.filepath), "states": {}}

    def pose(arr):
        sf.apply_pose_array(rig, names, arr)
        if installed:
            sr.solve(rig)

    for state, (frames, views) in PLAN.items():
        arrs = [poses[state][1][i] for i in frames]
        manifest["states"][state] = {"frames": frames, "views": {}}
        for view in views:
            direction = THREE_Q_DIR if view.startswith("3q") else GAME_DIR
            turntable.rotation_euler.z = {"g1": facing_turn(1), "g3": facing_turn(3)}.get(view, 0.0)
            if ground:
                ground.hide_render = view in ("g1", "g3")
            bpy.context.view_layer.update()
            sf.gk.aim_camera(cam, (0.0, 0.0, 0.0), direction, 1.0)
            bpy.context.view_layer.update()
            m3 = cam.matrix_world.to_3x3()
            right, upv = np.array(m3.col[0]), np.array(m3.col[1])
            paths = []
            if view == "3qc":                            # fixed-size close-up centred on the hips
                size = 1.3
                w = h = int(size * PPM[view])
                for i, arr in zip(frames, arrs):
                    pose(arr)
                    p = rig.matrix_world @ rig.pose.bones["pelvis"].head
                    target = Vector((p.x, p.y, max(p.z - 0.12, 0.3)))
                    sf.gk.aim_camera(cam, target, direction, size)
                    path = out_dir / f"{state}_{view}_{i:02d}.png"
                    sf.gk.render_png(cam, path, (w, h))
                    paths.append(str(path))
                manifest["states"][state]["views"][view] = {"paths": paths, "size": [w, h], "px_per_m": PPM[view]}
                continue
            b = [math.inf, -math.inf, math.inf, -math.inf]
            for arr in arrs:
                sf.apply_pose_array(rig, names, arr)      # framing without the skirt: same in both tags
                pts = framing_points(rig, body, keep)
                u, v = pts @ right, pts @ upv
                b = [min(b[0], u.min()), max(b[1], u.max()), min(b[2], v.min()), max(b[3], v.max())]
            margin = 0.12
            w = int(math.ceil((b[1] - b[0] + 2 * margin) * PPM[view] / 2) * 2)
            h = int(math.ceil((b[3] - b[2] + 2 * margin) * PPM[view] / 2) * 2)
            target = Vector(right * 0.5 * (b[0] + b[1]) + upv * 0.5 * (b[2] + b[3]))
            sf.gk.aim_camera(cam, target, direction, max(w, h) / PPM[view])
            scene.render.resolution_x, scene.render.resolution_y = w, h
            bpy.context.view_layer.update()
            x, y, _z = world_to_camera_view(scene, cam, Vector((0.0, 0.0, sf.GROUND_Z)))
            for i, arr in zip(frames, arrs):
                pose(arr)
                path = out_dir / f"{state}_{view}_{i:02d}.png"
                sf.gk.render_png(cam, path, (w, h))
                paths.append(str(path))
            manifest["states"][state]["views"][view] = {"paths": paths, "size": [w, h], "px_per_m": PPM[view],
                                                        "pivot_px": [round(x * w, 1), round((1 - y) * h, 1)]}
        sf.log(TAG, state, len(frames), "frames", views)
    turntable.rotation_euler.z = 0.0
    sf.reset_pose(rig)
    if installed:
        sr.reset(rig)
    sf.write_json(out_dir / "panels.json", manifest)
    sf.log("panels", out_dir)


main()
