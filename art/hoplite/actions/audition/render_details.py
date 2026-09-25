"""Per-frame detail strips and phase numbers for the chosen donors (headless Blender 4.4).

Reuses render_auditions.py's retarget, cameras and render settings. For each clip below it renders
every `step`-th frame of the range in both views and records per-frame numbers (hand, pelvis,
chest and foot positions, twist, lean) in audition/phases.json, which DONORS.md cites for its frame
ranges. compose_sheets.py lays the frames out as detail_<clip>.png.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/audition/render_details.py
"""

import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_auditions as ra  # noqa: E402  (also puts art/tools on sys.path)

ac, gk = ra.ac, ra.gk
PHASES = HERE / "phases.json"
FRAMES_DIR = HERE / "_work" / "detail_frames"
# (Hoplite action, library, clip, first, last, step)
DETAILS = [
    ("attack", "UAL1", "Punch_Cross", 0, 30, 1),
    ("idle", "UAL2", "Idle_Shield_Loop", 0, 75, 5),
    ("hit", "UAL1", "Hit_Chest", 0, 10, 1),
    ("death", "UAL1", "Death01", 0, 72, 2),
    ("run", "UAL1", "Jog_Fwd_Loop", 0, 28, 2),
    ("dig", "UAL2", "TreeChopping_Loop", 0, 29, 2),
    ("dig", "UAL2", "Farm_Harvest", 0, 75, 3),
    ("attack_overhead", "UAL2", "OverhandThrow", 0, 30, 1),
    ("sit", "UAL2", "LayToIdle", 10, 46, 2),
]


def per_frame(rig, frames):
    scene = bpy.context.scene
    rows, first, prev = [], None, None
    for f in frames:
        scene.frame_set(f)
        mw = rig.matrix_world
        p = {n: mw @ rig.pose.bones[n].head for n in ra.TRACK}
        first = first or p
        rel = {n: p[n] - first[n] for n in p}
        rows.append({
            "f": f,
            "hand_r_fwd": round(ra.fwd(rel["hand_r"]), 3), "hand_r_z": round(p["hand_r"].z, 3),
            "hand_r_speed": round((p["hand_r"] - prev["hand_r"]).length * ra.FPS, 2) if prev else 0.0,
            "hand_l_fwd": round(ra.fwd(rel["hand_l"]), 3), "hand_l_z": round(p["hand_l"].z, 3),
            "pelvis_fwd": round(ra.fwd(rel["pelvis"]), 3), "pelvis_z": round(p["pelvis"].z, 3),
            "pelvis_abs_fwd": round(ra.fwd(p["pelvis"]), 3), "pelvis_abs_right": round(ra.side(p["pelvis"]), 3),
            "chest_z": round(p["spine_03"].z, 3), "head_z": round(p["Head"].z, 3),
            "chest_twist": round(ra.wrap(ra.yaw(p["upperarm_r"], p["upperarm_l"])
                                         - ra.yaw(first["upperarm_r"], first["upperarm_l"])), 1),
            "hip_twist": round(ra.wrap(ra.yaw(p["thigh_r"], p["thigh_l"])
                                       - ra.yaw(first["thigh_r"], first["thigh_l"])), 1),
            "lean": round(math.degrees(math.atan2(ra.fwd(p["neck_01"] - p["pelvis"]),
                                                  (p["neck_01"] - p["pelvis"]).z)), 1),
            "foot_l_fwd": round(ra.fwd(rel["foot_l"]), 3), "foot_r_fwd": round(ra.fwd(rel["foot_r"]), 3),
            "foot_l_z": round(p["foot_l"].z, 3), "foot_r_z": round(p["foot_r"].z, 3),
        })
        prev = p
    return rows


def main():
    assert Path(bpy.data.filepath).resolve() == ra.BODY.resolve(), bpy.data.filepath
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = ra.FPS, 1.0
    ra.setup_render(scene)
    rig = bpy.data.objects[ra.RIG]
    turntable = bpy.data.objects[ra.TURNTABLE]
    ground = bpy.data.objects["Ground"]
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig]
    donors = {"UAL1": ra.import_donor("UAL1_Standard.glb", "UAL1_Donor"),
              "UAL2": ra.import_donor("UAL2_Standard.glb", "UAL2_Donor")}
    cams = {"3q": gk.three_quarter_camera(), "game": gk.game_camera()}
    directions = {"3q": (2.7, 5.0, -0.85),
                  "game": (0.0, math.cos(math.radians(30)), -math.sin(math.radians(30)))}
    turn = {"3q": 0.0, "game": math.radians(ra.GAME_FACING_DEG)}
    ppm = {"3q": ra.PPM_3Q, "game": ra.PPM_GAME}
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    for group, lib, clip, first, last, step in DETAILS:
        src = donors[lib]
        action = bpy.data.actions[clip]
        ac.play(src, action)
        start, end = (int(round(v)) for v in action.frame_range)
        shown = ac.retarget_action(src, rig, range(start, end + 1), f"DET_{lib}_{clip}")
        ac.play(rig, shown)
        turntable.rotation_euler.z = 0.0
        bpy.context.view_layer.update()
        rows = per_frame(rig, list(range(start, end + 1)))
        picks = list(range(first, last + 1, step))
        entry = {"group": group, "lib": lib, "clip": clip, "library": ra.LIBRARIES[lib],
                 "frame_range": [start, end], "fps": ra.FPS, "frames_shown": picks, "per_frame": rows,
                 "images": {}, "pivot_px": {}}
        for view in ("3q", "game"):
            turntable.rotation_euler.z = turn[view]
            ground.hide_render = view == "game"
            bpy.context.view_layer.update()
            right, up = ra.camera_axes(cams[view])
            b = [math.inf, -math.inf, math.inf, -math.inf]
            for f in picks:
                scene.frame_set(f)
                pts = ra.body_points(meshes)
                u, v = pts @ right, pts @ up
                b = [min(b[0], u.min()), max(b[1], u.max()), min(b[2], v.min()), max(b[3], v.max())]
            size = ra.fit_camera(cams[view], directions[view], b, ppm[view])
            scene.render.resolution_x, scene.render.resolution_y = size   # aspect for world_to_camera_view
            bpy.context.view_layer.update()   # the re-aimed camera's matrix_world is stale until updated
            x, y, _z = ra.world_to_camera_view(scene, cams[view], ra.Vector((0.0, 0.0, ra.GROUND_Z)))
            entry["pivot_px"][view] = [round(x * size[0], 1), round((1.0 - y) * size[1], 1)]
            paths = []
            for f in picks:
                scene.frame_set(f)
                path = FRAMES_DIR / f"{clip}_{view}_f{f:03d}.png"
                gk.render_png(cams[view], path, size)
                paths.append(str(path.relative_to(HERE)).replace("\\", "/"))
            entry["images"][view] = paths
        turntable.rotation_euler.z = 0.0
        out.append(entry)
        print(f"## detail {clip}: {len(picks)} frames")
    PHASES.write_text(json.dumps({"axes": "fwd/right relative to the unit (faces -Y); metres; frame 0 of the "
                                          "clip is the reference; heights are world Z above the review ground",
                                  "clips": out}, indent=1), encoding="utf-8")
    print("## wrote", PHASES)


if __name__ == "__main__":
    main()
