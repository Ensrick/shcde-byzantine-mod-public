"""Stage A donor auditions for the Byzantine Hoplite's actions (headless Blender 4.4).

Input is the plain shared body, art/shared_humanoid/shared_humanoid.blend, which is never saved.
Each UAL1/UAL2 Standard clip (CC0) is retargeted onto the body's rig with
anim_cookbook.retarget_action; the approved guard idle and Sol's V2 mixed walk are appended from
the spearman files for comparison (same rest pose as the plain rig, measured max difference 0.0).

For every candidate the script renders 8 evenly spaced frames in two views with gear_kit's cameras:
  - the three-quarter camera, about 300 px tall (180 px per metre), the unit facing -Y;
  - the game camera (orthographic, 30 degrees, from -Y) at about 90 px tall (60 px per metre),
    the unit turned to native facing 1 (right), so forward motion reads across the screen.
All candidates of one Hoplite action share one camera and canvas, so they compare directly.
It also measures each clip on the retargeted rig and writes audition/manifest.json.
compose_sheets.py (system Python with Pillow) turns the manifest into the labelled sheets.

Run from the repository root (low priority, see ANIMATION_PLAYBOOK.md appendix A):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/audition/render_auditions.py
Optional after "--": --groups idle,walk   (render only those actions; the manifest keeps the rest)
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
sys.path.insert(0, str(ART / "tools"))
import anim_cookbook as ac  # noqa: E402
import gear_kit as gk  # noqa: E402

BODY = ART / "shared_humanoid" / "shared_humanoid.blend"
ASSETS = ART / "shared_humanoid" / "assets"
SPEARMAN = ART / "hoplite" / "shared_spearman" / "shared_spearman.blend"
V2_WALK = (ART / "hoplite" / "shared_spearman" / "candidates" / "ual2_walk"
           / "Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend")
FRAMES_DIR = HERE / "_work" / "frames"
MANIFEST = HERE / "manifest.json"

FPS = 30                 # UAL clips are sampled at 30 fps; importing at 30 keeps keys on whole frames
SAMPLES = 8
PPM_3Q = 180.0           # pixels per metre: standing body about 300 px tall
PPM_GAME = 60.0          # standing body about 90 px tall in the 30-degree game view
MARGIN_M = 0.05
GAME_FACING_DEG = 90.0   # turn the unit, not the camera: -Y facing turned +90 = native facing 1
GROUND_Z = -0.004        # the review ground plane; the unit's pivot is the origin on it
RIG = "Shared_Humanoid_CC0_Rig"
TURNTABLE = "Shared_Humanoid_Height"

LIBRARIES = {
    "UAL1": "UAL1 Standard (CC0)",
    "UAL2": "UAL2 Standard (CC0)",
    "spearman": "approved spearman action (shared_spearman.blend)",
    "v2walk": "Sol's V2 mixed walk candidate (ual2_walk)",
}
# (Hoplite action, library key, clip, loops, play reversed)
CANDIDATES = [
    ("idle", "UAL2", "Idle_Shield_Loop", True, False),
    ("idle", "UAL1", "Idle_Loop", True, False),
    ("idle", "UAL1", "Sword_Idle", True, False),   # no _Loop suffix, but first and last poses match
    ("idle", "spearman", "Byzantine_Spear_Guard_Idle", True, False),
    ("walk", "UAL2", "Walk_Carry_Loop", True, False),
    ("walk", "UAL1", "Walk_Loop", True, False),
    ("walk", "UAL1", "Walk_Formal_Loop", True, False),
    ("walk", "v2walk", "CANDIDATE_Byzantine_Walk_Carry_Mixed_V2", True, False),
    ("run", "UAL1", "Jog_Fwd_Loop", True, False),
    ("run", "UAL1", "Sprint_Loop", True, False),
    ("attack", "UAL1", "Punch_Jab", False, False),
    ("attack", "UAL1", "Punch_Cross", False, False),
    ("attack", "UAL2", "Sword_Regular_A", False, False),
    ("attack", "UAL2", "Sword_Regular_B", False, False),
    ("attack", "UAL2", "Sword_Regular_C", False, False),
    ("attack", "UAL2", "Shield_OneShot", False, False),
    ("attack", "UAL2", "Shield_Dash", False, False),
    ("attack", "UAL2", "Sword_Dash", False, False),
    ("hit", "UAL1", "Hit_Chest", False, False),
    ("hit", "UAL1", "Hit_Head", False, False),
    ("hit", "UAL2", "Hit_Knockback", False, False),
    ("death", "UAL1", "Death01", False, False),
    ("death", "UAL2", "LayToIdle", False, True),
    ("dig", "UAL2", "TreeChopping_Loop", True, False),
    ("dig", "UAL2", "Farm_Harvest", False, False),
    ("dig", "UAL2", "Farm_PlantSeed", False, False),
    ("dig", "UAL1", "Fixing_Kneeling", False, False),
    # Beyond the Stage A brief: states that art/hoplite/CARRIER_PIKEMAN.md found in the carrier.
    ("attack_overhead", "UAL2", "OverhandThrow", False, False),
    ("attack_overhead", "UAL1", "Sword_Attack", False, False),
    ("death_forward", "UAL1", "Roll", False, False),
    ("death_forward", "UAL1", "Swim_Fwd_Loop", True, False),
    ("celebrate", "UAL2", "Yes", False, False),
    ("celebrate", "UAL2", "Idle_Rail_Call", False, False),
    ("celebrate", "UAL1", "Idle_Torch_Loop", True, False),
    ("celebrate", "UAL2", "Idle_Lantern_Loop", True, False),
    ("sit", "UAL2", "LayToIdle", False, False),
    ("sit", "UAL1", "Sitting_Enter", False, False),
    ("sit", "UAL1", "Sitting_Idle_Loop", True, False),
    ("sit", "UAL1", "Sitting_Exit", False, False),
]
TRACK = ("pelvis", "spine_03", "neck_01", "Head", "hand_r", "hand_l", "upperarm_r", "upperarm_l",
         "thigh_r", "thigh_l", "foot_r", "foot_l", "ball_r", "ball_l")


def import_donor(glb, name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / glb))
    new = [o for o in bpy.data.objects if o not in before]
    for obj in new:
        obj.hide_render = True
    rig = next(o for o in new if o.type == "ARMATURE")
    rig.name = name
    return rig


def append_action(path, name):
    with bpy.data.libraries.load(str(path), link=False) as (_src, dst):
        dst.actions = [name]
    action = dst.actions[0]
    assert action is not None, (path, name)
    return action


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    groups = None
    if "--groups" in argv:
        groups = set(argv[argv.index("--groups") + 1].split(","))
    return groups


# --------------------------------------------------------------------------- measuring

def fwd(v):
    return -v.y      # the unit faces -Y at turntable 0


def side(v):
    return -v.x      # the unit's right is -X


def yaw(a, b):
    d = b - a
    return math.degrees(math.atan2(d.y, d.x))


def wrap(angle):
    return (angle + 180.0) % 360.0 - 180.0


def span(values):
    return [round(min(values), 3), round(max(values), 3)]


def measure(rig, frames, feet):
    """World-space motion summary along the displayed timeline (turntable at 0)."""
    scene = bpy.context.scene
    rows, soles = [], []
    for f in frames:
        scene.frame_set(f)
        mw = rig.matrix_world
        rows.append({n: mw @ rig.pose.bones[n].head for n in TRACK})
        co, _ = ac.world_mesh(feet)
        soles.append(float(co[:, 2].min()))
    first = rows[0]
    out = {}
    for n in ("pelvis", "spine_03", "Head", "hand_r", "hand_l"):
        d = [r[n] - first[n] for r in rows]
        out[n] = {"fwd": span([fwd(v) for v in d]), "right": span([side(v) for v in d]),
                  "up": span([v.z for v in d])}
    for n in ("hand_r", "hand_l"):
        ext = [fwd(r[n] - r["spine_03"]) for r in rows]
        out[n]["reach_from_chest_fwd"] = span(ext)
        speeds = [(rows[i + 1][n] - rows[i][n]).length * FPS for i in range(len(rows) - 1)]
        peak = int(np.argmax(speeds)) if speeds else 0
        out[n]["peak_speed_m_s"] = round(max(speeds), 2) if speeds else 0.0
        out[n]["peak_speed_at"] = frames[peak] if speeds else frames[0]
        travel = [fwd(r[n] - first[n]) for r in rows]
        top = max(travel)
        out[n]["max_fwd_at"] = frames[int(np.argmax(travel))]
        if top > 0.05:
            f10 = next(i for i, t in enumerate(travel) if t >= 0.1 * top)
            f90 = next(i for i, t in enumerate(travel) if t >= 0.9 * top)
            out[n]["fwd_10_to_90_frames"] = [frames[f10], frames[f90]]
    chest = [wrap(yaw(r["upperarm_r"], r["upperarm_l"]) - yaw(first["upperarm_r"], first["upperarm_l"]))
             for r in rows]
    hips = [wrap(yaw(r["thigh_r"], r["thigh_l"]) - yaw(first["thigh_r"], first["thigh_l"])) for r in rows]
    lean = [math.degrees(math.atan2(fwd(r["neck_01"] - r["pelvis"]), (r["neck_01"] - r["pelvis"]).z))
            for r in rows]
    out["chest_twist_deg"] = span(chest)      # + turns the chest to the unit's left (right shoulder forward)
    out["hip_twist_deg"] = span(hips)
    out["lean_fwd_deg"] = span(lean)
    for n in ("foot_l", "foot_r"):
        d = [(r[n] - first[n]) for r in rows]
        planar = [v.xy.length for v in d]
        i = int(np.argmax(planar))
        out[n] = {"max_move_m": round(planar[i], 3), "at": frames[i], "fwd_at_max": round(fwd(d[i]), 3),
                  "end_offset_fwd": round(fwd(d[-1]), 3), "end_offset_right": round(side(d[-1]), 3)}
    out["sole_min_z"] = round(min(soles), 3)
    pel = [r["pelvis"].z for r in rows]
    out["pelvis_z"] = {"start": round(pel[0], 3), "min": round(min(pel), 3), "end": round(pel[-1], 3)}
    low = next((frames[i] for i, z in enumerate(pel) if z < 0.35), None)
    out["pelvis_below_0.35m_at"] = low
    return out


def seam_degrees(rig, first, last):
    scene = bpy.context.scene
    scene.frame_set(first)
    a = {pb.name: pb.matrix_basis.to_quaternion() for pb in rig.pose.bones}
    scene.frame_set(last)
    worst = 0.0
    for pb in rig.pose.bones:
        d = math.degrees(a[pb.name].rotation_difference(pb.matrix_basis.to_quaternion()).angle)
        worst = max(worst, min(d, 360.0 - d))
    return round(worst, 3)


# --------------------------------------------------------------------------- framing and rendering

def body_points(meshes):
    return np.vstack([ac.world_mesh(obj)[0] for obj in meshes])


def camera_axes(cam):
    m = cam.matrix_world.to_3x3()
    return np.array(m.col[0]), np.array(m.col[1])


def fit_camera(cam, direction, bounds, ppm):
    """Aim `cam` so the projected bounds (u0, u1, v0, v1) fill the canvas at `ppm`."""
    u0, u1, v0, v1 = bounds
    right, up = camera_axes(cam)
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    target = Vector(right * uc + up * vc)
    w = int(math.ceil((u1 - u0 + 2 * MARGIN_M) * ppm / 2) * 2)
    h = int(math.ceil((v1 - v0 + 2 * MARGIN_M) * ppm / 2) * 2)
    gk.aim_camera(cam, target, direction, max(w, h) / ppm)
    cam.data.sensor_fit = "AUTO"
    return w, h


def setup_render(scene):
    r = scene.render
    r.engine = "BLENDER_WORKBENCH"
    r.film_transparent = True
    r.fps, r.fps_base = FPS, 1.0
    scene.display.render_aa = "8"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "TEXTURE"
    sh.show_shadows = sh.show_cavity = sh.show_object_outline = sh.show_specular_highlight = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"


def main():
    only = args()
    assert Path(bpy.data.filepath).resolve() == BODY.resolve(), bpy.data.filepath
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = FPS, 1.0
    setup_render(scene)
    rig = bpy.data.objects[RIG]
    turntable = bpy.data.objects[TURNTABLE]
    feet = bpy.data.objects["Male_Peasant_Feet"]
    ground = bpy.data.objects["Ground"]
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig]
    donors = {"UAL1": import_donor("UAL1_Standard.glb", "UAL1_Donor"),
              "UAL2": import_donor("UAL2_Standard.glb", "UAL2_Donor")}
    cams = {"3q": gk.three_quarter_camera(), "game": gk.game_camera()}
    directions = {"3q": (2.7, 5.0, -0.85),
                  "game": (0.0, math.cos(math.radians(30)), -math.sin(math.radians(30)))}
    turn = {"3q": 0.0, "game": math.radians(GAME_FACING_DEG)}
    ppm = {"3q": PPM_3Q, "game": PPM_GAME}

    entries, bounds = [], {}
    for group, lib, clip, loops, reverse in CANDIDATES:
        if lib in ("UAL1", "UAL2"):
            src = donors[lib]
            action = bpy.data.actions[clip]
            ac.play(src, action)
            start, end = (int(round(v)) for v in action.frame_range)
            shown = ac.retarget_action(src, rig, range(start, end + 1), f"AUD_{lib}_{clip}")
            single, worst = ac.joint_direction_error(src, rig, range(start, end + 1))
            retarget = {"single_child_deg": round(single, 3), "worst_deg": round(worst, 3)}
        else:
            shown = append_action(SPEARMAN if lib == "spearman" else V2_WALK, clip)
            ac.play(rig, shown)
            start, end = (int(round(v)) for v in shown.frame_range)
            retarget = None
        timeline = list(range(end, start - 1, -1)) if reverse else list(range(start, end + 1))
        n = end - start
        if loops:
            picks = [timeline[round(i * n / SAMPLES)] for i in range(SAMPLES)]
        else:
            picks = [timeline[round(i * n / (SAMPLES - 1))] for i in range(SAMPLES)]
        turntable.rotation_euler.z = 0.0
        entry = {"group": group, "library": LIBRARIES[lib], "lib": lib, "clip": clip, "loops": loops,
                 "reversed": reverse, "frame_range": [start, end], "fps": FPS,
                 "duration_s": round(n / FPS, 3), "frames_shown": picks,
                 "first_last_diff_deg": seam_degrees(rig, start, end), "retarget_error": retarget,
                 "action_on_rig": shown.name, "metrics": measure(rig, timeline, feet)}
        entry["_action"] = shown
        entries.append(entry)
        if only and group not in only:
            continue
        for view in ("3q", "game"):
            turntable.rotation_euler.z = turn[view]
            bpy.context.view_layer.update()
            right, up = camera_axes(cams[view])
            for f in picks:
                scene.frame_set(f)
                pts = body_points(meshes)
                u, v = pts @ right, pts @ up
                b = bounds.setdefault((group, view), [math.inf, -math.inf, math.inf, -math.inf])
                b[0], b[1] = min(b[0], u.min()), max(b[1], u.max())
                b[2], b[3] = min(b[2], v.min()), max(b[3], v.max())
        print(f"## measured {group} {lib} {clip} frames {start}-{end} retarget {retarget}")

    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    canvases = {}
    for entry in entries:
        group = entry["group"]
        if only and group not in only:
            continue
        ac.play(rig, entry["_action"])
        entry["images"] = {}
        for view in ("3q", "game"):
            turntable.rotation_euler.z = turn[view]
            ground.hide_render = view == "game"
            bpy.context.view_layer.update()
            if (group, view) not in canvases:
                canvases[(group, view)] = fit_camera(cams[view], directions[view], bounds[(group, view)], ppm[view])
            else:
                fit_camera(cams[view], directions[view], bounds[(group, view)], ppm[view])
            size = canvases[(group, view)]
            # world_to_camera_view reads the aspect from the render size and the camera's matrix_world,
            # which is stale after re-aiming until the view layer updates
            scene.render.resolution_x, scene.render.resolution_y = size
            bpy.context.view_layer.update()
            x, y, _z = world_to_camera_view(scene, cams[view], Vector((0.0, 0.0, GROUND_Z)))
            entry.setdefault("pivot_px", {})[view] = [round(x * size[0], 1), round((1.0 - y) * size[1], 1)]
            paths = []
            for f in entry["frames_shown"]:
                scene.frame_set(f)
                path = FRAMES_DIR / f"{group}_{entry['lib']}_{entry['clip']}_{view}_f{f:03d}.png"
                gk.render_png(cams[view], path, size)
                paths.append(str(path.relative_to(HERE)).replace("\\", "/"))
            entry["images"][view] = paths
        print(f"## rendered {group} {entry['clip']}")
    turntable.rotation_euler.z = 0.0

    old = {}
    if MANIFEST.exists():
        old = {(e["group"], e["clip"]): e for e in json.loads(MANIFEST.read_text(encoding="utf-8"))["candidates"]}
    out = []
    for entry in entries:
        entry.pop("_action")
        if only and entry["group"] not in only and (entry["group"], entry["clip"]) in old:
            for key in ("images", "pivot_px"):
                entry[key] = old[(entry["group"], entry["clip"])].get(key, {})
        out.append(entry)
    manifest = {
        "blender": bpy.app.version_string, "body": str(BODY.relative_to(ART.parent)).replace("\\", "/"),
        "render": {"engine": "Workbench, studio light, texture colour, 8x AA", "fps": FPS,
                   "three_quarter": {"camera": "gear_kit.three_quarter_camera", "px_per_m": PPM_3Q,
                                     "unit_facing": "-Y (front)"},
                   "game": {"camera": "gear_kit.game_camera (ortho, 30 deg, from -Y)", "px_per_m": PPM_GAME,
                            "unit_facing": "native facing 1 (right), unit turned +90 deg"}},
        "axes": "fwd = the unit's forward (-Y), right = the unit's right (-X), up = +Z; metres, frame 0 of "
                "the displayed timeline is the reference; chest/hip twist + = right shoulder/hip forward",
        "candidates": out,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("## wrote", MANIFEST)


if __name__ == "__main__":
    main()
