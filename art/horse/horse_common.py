"""Shared helpers for the horse (headless Blender 4.4).

The horse is Quaternius' CC0 horse from the Ultimate Animated Animal Pack (SOURCES.md). build_horse.py
turns the source file into Horse_RealSize.blend (withers 1.5 m, every scale 1). The review renders follow
the Hoplite's conventions (art/hoplite/actions/README.md): Workbench, studio light, the game camera
(orthographic, 30 deg down from -Y) at 57.37 px/m for native facings 1 and 3, and a three-quarter view.
Facing n turns the subject by (3 - n) x 45 deg about Z; the unit faces -Y at turn 0 (facing 3).

Gait timing: both carriers play one 16-phase gait cycle (+16 x frames) in 32 updates at 40 per second
(0.8 s): CARRIER_KNIGHT.md (walk and gallop) and CARRIER_HORSE_ARCHER.md (ride). The review movies show
32 samples per cycle, one update each; the on-screen split between primary and x frames is not measured.
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path.insert(0, str(ART / "tools"))
import anim_cookbook as ac  # noqa: E402
import gear_kit as gk  # noqa: E402
from review_storage_guard import check_review_frames  # noqa: E402

SOURCE = HERE / "assets" / "Horse.blend"
REAL = HERE / "Horse_RealSize.blend"
DATA = HERE / "data"
REVIEW = HERE / "review"
WORK = HERE / "_work"
HUMANOID = ART / "shared_humanoid" / "candidates" / "uniform_scale" / "Byzantine_Spearman_UniformScale_CANDIDATE.blend"
HUMANOID_TURNTABLE = "Shared_Humanoid_Height"
HUMANOID_RIG = "Shared_Humanoid_CC0_Rig"

RIG = "AnimalArmature"
MESH = "Horse"
TURNTABLE = "Horse_Turntable"
REVIEW_TURNTABLE = "Review_Turntable"
FPS = 30
WITHERS_M = 1.5
HOOVES = {"FL": "FF.L", "FR": "FF.R", "HL": "FFB.L", "HR": "FFB.R"}    # bone tails touch the ground
HOOF_NAMES = {"FL": "left fore", "FR": "right fore", "HL": "left hind", "HR": "right hind"}
GROUND_Z = -0.004                  # the Hoplite's review ground
CONTACT_Z = GROUND_Z + 0.001       # a standing hoof's lowest point, like a planted sole
STANCE_MM = 35.0                   # a hoof within this height of the ground counts as planted

GAME_PPM = 57.37                   # the Hoplite's B2 game scale (px per m at true size)
PPM = {"3q": 120.0, "mp4": 150.0, "g1": GAME_PPM, "g3": GAME_PPM}
GAME_DIR = (0.0, math.cos(math.radians(30)), -math.sin(math.radians(30)))
# The Hoplite's three-quarter camera (2.7, 5.0, -0.85) looks 28 deg off the nose, which shows a horse almost
# head-on; the horse's turns the same camera to 55 deg off the nose (front right), same height and distance.
THREE_Q_DIR = (4.65, 3.26, -0.85)
UPDATES_PER_S = 40
CYCLE_UPDATES = 32


def facing_turn(native):
    """Turntable angle that shows native facing `native` (0 right-back ... 3 front ... 7 back)."""
    return math.radians((3 - native) * 45)


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return path


# --------------------------------------------------------------------------- playback and sampling

def play(rig, action):
    ac.play(rig, action)


def frame_set(t):
    f = math.floor(t)
    bpy.context.scene.frame_set(int(f), subframe=float(t - f))


def hoof_points(rig):
    mw = rig.matrix_world
    return {k: np.array(mw @ rig.pose.bones[b].tail) for k, b in HOOVES.items()}


def mesh_points(obj):
    return ac.world_mesh(obj)[0]


def bone_points(rig):
    mw = rig.matrix_world
    return np.array([list(mw @ pb.head) + list(mw @ pb.tail) for pb in rig.pose.bones]).reshape(-1, 3)


# --------------------------------------------------------------------------- gait measurements

def _runs(flags):
    """Cyclic runs of True in a boolean list: [(start, length), ...]."""
    n = len(flags)
    if all(flags):
        return [(0, n)]
    start = next(i for i in range(n) if not flags[i])
    runs, i = [], 0
    while i < n:
        j = (start + i) % n
        if flags[j]:
            k = 0
            while k < n and flags[(j + k) % n]:
                k += 1
            runs.append((j, k))
            i += k
        else:
            i += 1
    return runs


def gait_report(rig, mesh, action, first, cycle, step=0.25):
    """Footfalls, duty factors, stance slip and loop closure of a cyclic action.

    `first` and `cycle` are source frames: the loop is [first, first + cycle). Hooves are sampled every
    `step` frames. Stance = a hoof within STANCE_MM of the ground. For an in-place gait the planted
    hooves ride a ground moving backwards (+Y) at one constant speed: `slip_mm` is the largest departure
    of a planted hoof from a straight constant-speed track fitted to its stance, and the per-hoof speeds
    show whether all hooves agree on the ground speed."""
    play(rig, action)
    n = int(round(cycle / step))
    times = [first + i * step for i in range(n)]
    tracks = {k: [] for k in HOOVES}
    for t in times:
        frame_set(t)
        for k, p in hoof_points(rig).items():
            tracks[k].append(p)
    tracks = {k: np.array(v) for k, v in tracks.items()}
    fps = bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
    hooves = {}
    for k, tr in tracks.items():
        flags = list(tr[:, 2] - GROUND_Z < STANCE_MM / 1000.0)
        runs = _runs(flags)
        runs = [r for r in runs if r[1] * step >= 1.0]            # ignore grazes shorter than one frame
        if not runs:
            hooves[k] = {"stance": []}
            continue
        stances = []
        for s, length in runs:
            idx = [(s + i) % n for i in range(length)]
            t = np.array([i * step for i in range(length)]) / fps
            y = tr[idx, 1]
            A = np.vstack([t, np.ones_like(t)]).T
            (v, c), *_ = np.linalg.lstsq(A, y, rcond=None)
            dev = np.abs(y - (v * t + c)).max()
            inst = np.diff(y) / (step / fps)
            stances.append({"touchdown_frame": round(first + s * step, 2), "frames": round(length * step, 2),
                            "speed_m_s": round(float(v), 3), "slip_mm": round(float(dev) * 1000, 1),
                            "inst_speed_m_s": [round(float(inst.min()), 3), round(float(inst.max()), 3)],
                            "lowest_mm": round(float((tr[idx, 2].min() - GROUND_Z) * 1000), 1)})
        total = sum(r[1] for r in runs) * step
        hooves[k] = {"stance": stances, "duty": round(total / cycle, 3),
                     "lift_mm_max": round(float((tr[:, 2].max() - GROUND_Z) * 1000), 1)}
    order = sorted(((h["stance"][0]["touchdown_frame"] - first) % cycle, k) for k, h in hooves.items() if h["stance"])
    speeds = [s["speed_m_s"] for h in hooves.values() for s in h["stance"]]
    ground = float(np.median(speeds)) if speeds else 0.0
    return {"action": action.name, "first": first, "cycle_frames": cycle, "cycle_s": round(cycle / fps, 3),
            "footfall_order": [f"{HOOF_NAMES[k]} @ {first + t:.2f}" for t, k in order],
            "hooves": hooves, "ground_speed_m_s": round(ground, 3),
            "stride_m": round(ground * cycle / fps, 3),
            "stride_speed_at_0p8s_m_s": round(ground * cycle / fps / (CYCLE_UPDATES / UPDATES_PER_S), 3),
            "loop": loop_report(rig, mesh, action, first, cycle)}


def loop_report(rig, mesh, action, first, cycle):
    """Loop closure: the pose at first + cycle against first (bone joints and skinned vertices, mm), and
    the seam step (the last frame into the first) against the steps inside the loop."""
    play(rig, action)
    frames = [first + i for i in range(int(cycle))]
    pts = []
    for f in frames + [first + cycle]:
        frame_set(f)
        pts.append(mesh_points(mesh))
    frame_set(first)
    b0 = bone_points(rig)
    frame_set(first + cycle)
    b1 = bone_points(rig)
    steps = [float(np.linalg.norm(pts[i + 1] - pts[i], axis=1).max()) for i in range(len(frames) - 1)]
    seam = float(np.linalg.norm(pts[0] - pts[len(frames) - 1], axis=1).max())
    return {"end_vs_start_bones_mm": round(float(np.linalg.norm(b1 - b0, axis=1).max()) * 1000, 1),
            "end_vs_start_mesh_mm": round(float(np.linalg.norm(pts[-1] - pts[0], axis=1).max()) * 1000, 1),
            "seam_step_mm": round(seam * 1000, 1),
            "inner_step_mm": [round(min(steps) * 1000, 1), round(float(np.median(steps)) * 1000, 1),
                              round(max(steps) * 1000, 1)]}


# --------------------------------------------------------------------------- scenes

def append_horse(path=REAL):
    """Append the real-size horse (turntable, armature, mesh and every action) into the open file."""
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in (TURNTABLE, RIG, MESH)]
        dst.actions = list(src.actions)
    for obj in dst.objects:
        bpy.context.scene.collection.objects.link(obj)
    return bpy.data.objects[TURNTABLE], bpy.data.objects[RIG], bpy.data.objects[MESH]


def review_turntable(children):
    """One empty at the origin that turns every subject together for the facings."""
    tt = bpy.data.objects.get(REVIEW_TURNTABLE)
    if tt is None:
        tt = bpy.data.objects.new(REVIEW_TURNTABLE, None)
        bpy.context.scene.collection.objects.link(tt)
    bpy.context.view_layer.update()                # world matrices of freshly moved children
    for child in children:
        mw = child.matrix_world.copy()
        child.parent = tt
        child.matrix_parent_inverse = Matrix.Identity(4)
        child.matrix_world = mw
    return tt


def humanoid_meshes():
    rig = bpy.data.objects.get(HUMANOID_RIG)
    if rig is None:
        return []

    def under(o):
        while o.parent is not None:
            if o.parent == rig:
                return True
            o = o.parent
        return False
    return [o for o in bpy.data.objects if o.type == "MESH" and under(o)]


# --------------------------------------------------------------------------- rendering

def setup_render(transparent=True):
    scene = bpy.context.scene
    r = scene.render
    r.engine = "BLENDER_WORKBENCH"
    r.film_transparent = transparent
    scene.display.render_aa = "8"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "TEXTURE"
    sh.show_shadows = sh.show_cavity = sh.show_object_outline = sh.show_specular_highlight = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"


def _axes(cam):
    m = cam.matrix_world.to_3x3()
    return np.array(m.col[0]), np.array(m.col[1])


def render_views(state, count, pose, meshes, labels, views=("3q", "g1", "g3"), tag="phase", ppm=None,
                 transparent=True, turntable=None):
    """Render `count` frames from each view on one fitted canvas per view (the Hoplite's render_views).
    `pose(i)` poses the scene for frame i; `meshes()` lists the objects that frame the camera."""
    ppm = dict(PPM, **(ppm or {}))
    setup_render(transparent)
    turntable = turntable or bpy.data.objects[REVIEW_TURNTABLE]
    cams, dirs, turn = {}, {}, {}
    for view in views:
        if view.startswith("g"):
            dirs[view], turn[view] = GAME_DIR, facing_turn(int(view[1:]))
        else:
            dirs[view], turn[view] = THREE_Q_DIR, 0.0
        # aimed along its own direction before the bounds are measured on its axes
        cams[view] = gk.aim_camera(gk.ensure_camera(f"Horse_{view}_Camera"), (0.0, 0.0, 1.0), dirs[view], 3.0)
    out_dir = WORK / state
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"state": state, "tag": tag, "labels": labels, "views": {}}
    storage_bytes = 0
    for view in views:
        cam = cams[view]
        turntable.rotation_euler.z = turn[view]
        bpy.context.view_layer.update()
        right, up = _axes(cam)
        b = [math.inf, -math.inf, math.inf, -math.inf]
        for i in range(count):
            pose(i)
            pts = np.vstack([mesh_points(o) for o in meshes() if not o.hide_render])
            u, v = pts @ right, pts @ up
            b = [min(b[0], u.min()), max(b[1], u.max()), min(b[2], v.min()), max(b[3], v.max())]
        margin = 0.05
        w = int(math.ceil((b[1] - b[0] + 2 * margin) * ppm[view] / 2) * 2)
        h = int(math.ceil((b[3] - b[2] + 2 * margin) * ppm[view] / 2) * 2)
        storage_bytes = check_review_frames(w, h, count, accumulated_bytes=storage_bytes)
        target = Vector(right * 0.5 * (b[0] + b[1]) + up * 0.5 * (b[2] + b[3]))
        gk.aim_camera(cam, target, dirs[view], max(w, h) / ppm[view])
        bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = w, h
        bpy.context.view_layer.update()
        x, y, _z = world_to_camera_view(bpy.context.scene, cam, Vector((0.0, 0.0, GROUND_Z)))
        paths = []
        for i in range(count):
            pose(i)
            path = out_dir / f"{tag}_{view}_{i:02d}.png"
            gk.render_png(cam, path, (w, h))
            paths.append(str(path))
        manifest["views"][view] = {"paths": paths, "size": [w, h], "px_per_m": ppm[view],
                                   "pivot_px": [round(x * w, 1), round((1 - y) * h, 1)]}
    turntable.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    return manifest


def render_mp4(state, count, pose, meshes, sequence, name, fps=UPDATES_PER_S, turntable=None):
    """A three-quarter movie at game timing: `sequence` is [(frame index, updates), ...], 40 updates per
    second. Frames are rendered once each and held by the sequencer."""
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("Horse_World")
    scene.world = world
    world.color = (0.30, 0.31, 0.33)
    manifest = render_views(state, count, pose, meshes, [str(i) for i in range(count)], views=("mp4",),
                            tag=f"mp4_{name}", transparent=False, turntable=turntable)
    frames = manifest["views"]["mp4"]["paths"]
    w, h = manifest["views"]["mp4"]["size"]
    movie = REVIEW / f"{name}_game_timing_{fps}fps.mp4"
    REVIEW.mkdir(parents=True, exist_ok=True)
    seq_scene = bpy.data.scenes.new("Horse_MP4")
    editor = seq_scene.sequence_editor_create()
    t = 1
    for index, updates in sequence:
        strip = editor.strips.new_image(f"s{t}", frames[index], channel=1, frame_start=t)
        strip.frame_final_duration = updates
        t += updates
    r = seq_scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.fps, r.fps_base = fps, 1.0
    r.use_sequencer, r.use_compositing = True, False
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format, r.ffmpeg.codec = "MPEG4", "H264"
    r.ffmpeg.constant_rate_factor, r.ffmpeg.ffmpeg_preset = "HIGH", "GOOD"
    seq_scene.frame_start, seq_scene.frame_end = 1, t - 1
    r.filepath = str(movie)
    bpy.ops.render.render(animation=True, scene=seq_scene.name)
    bpy.data.scenes.remove(seq_scene)
    setup_render(transparent=True)
    clip = bpy.data.movieclips.load(str(movie))
    assert clip.frame_duration == t - 1 and tuple(clip.size) == (w, h), (clip.frame_duration, tuple(clip.size))
    bpy.data.movieclips.remove(clip)
    print("## movie", movie, t - 1, "frames", w, "x", h)
    return str(movie)


def write_sheet_manifest(state, blocks, title, notes, movie=None, per_row=12):
    return write_json(WORK / state / "sheet.json", {"state": state, "title": title, "notes": notes,
                                                    "blocks": blocks, "movie": movie, "per_row": per_row})
