"""Workbench frames of the Hoplite rest for the 2026-09-29 preview package.

Renders INSTALLED (B4, art/hoplite/actions/b4_rest_shield/rest.json, the source the installed atlas
records) and candidate C (b5_rest_planted/lateral/rest.json), 32 phases each, from a close
three-quarter view on his front-left (the shield side) and from both true sides, on one fitted canvas
per view so the two versions compare frame for frame. Writes <out>/<version>/<view>_<phase>.png and
<out>/metrics.json: ankle spacing, the shield's lowest vertex against the ankles, foot travel, and the
screen positions the proof frame draws. Every input is read only; make_package.py turns the frames
into the GIFs and the proof frame.

  & 'C:\\Program Files\\Blender Foundation\\Blender 4.4\\blender.exe' --background -t 2 --factory-startup `
      --python-exit-code 1 art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
      --python art/hoplite/review/rest_preview_2026-09-29/render_3d_frames.py -- --out <dir>
"""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
ACTIONS = HERE.parents[1] / "actions"
sys.path.insert(0, str(ACTIONS))
sys.dont_write_bytecode = True

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common  # noqa: F401,E402  (the B3 power grip, as render_hoplite_rest.py imports it)
import gear_kit as gk  # noqa: E402

VERSIONS = {
    "installed": (ACTIONS / "b4_rest_shield" / "rest.json", "Hoplite_B4_Rest_Shield_Phases"),
    "C": (ACTIONS / "b5_rest_planted" / "lateral" / "rest.json", "Hoplite_B5_Rest_Lateral_Phases"),
}
# view: the direction the camera looks, in armature space (the unit faces -Y; +X is his left)
VIEWS = {
    "3q": (-2.7, 5.0, -0.85),        # from his front-left and above: b1.THREE_Q_DIR mirrored to the shield side
    "side_left": (-1.0, 0.0, 0.0),   # true side from his left, the shield nearest the camera
    "side_right": (1.0, 0.0, 0.0),   # true side from his right
}
PPM = 220.0
MARGIN = 0.08


def load(version):
    path, name = VERSIONS[version]
    raw = path.read_bytes()
    act = json.loads(raw.decode("utf-8"))
    action = act["actions"][name]
    n = len(action["frames"])
    rq, loc = action["rotation_quaternion"], action["location"]
    missing = [b for b in b1.BODY if b not in rq]
    assert n == 32 and not missing, (n, missing)
    poses = [{b: (Quaternion(rq[b][i]), Vector(loc[b][i]) if b in loc else Vector()) for b in b1.BODY}
             for i in range(n)]
    rows = act["meta"]["objects_armature_space_4x4_row_major"]
    assert set(rows) == {b2.SHIELD}, sorted(rows)
    mats = [Matrix([flat[j:j + 4] for j in range(0, 16, 4)]) for flat in rows[b2.SHIELD]]
    assert len(mats) == n
    return poses, mats, {"file": path.relative_to(REPO).as_posix(), "action": name,
                         "sha256": hashlib.sha256(raw).hexdigest().upper()}


def r3(v):
    return [round(float(x), 4) for x in v]


def measure(ctx, cams, sizes):
    """Ankles, the shield's lowest and front-most vertices (armature space), and their screen positions."""
    rig = ctx.rig
    mw = rig.matrix_world
    inv = np.array(mw.inverted(), dtype=float)
    fl, fr = rig.pose.bones["foot_l"].head.copy(), rig.pose.bones["foot_r"].head.copy()
    mid = (fl + fr) / 2
    co, _normals = b1.ac.world_mesh(ctx.props[b2.SHIELD])
    arm = (np.c_[co, np.ones(len(co))] @ inv.T)[:, :3]
    low = arm[int(arm[:, 2].argmin())]
    front = arm[int(arm[:, 1].argmin())]
    entry = {"ankle_l_m": r3(fl), "ankle_r_m": r3(fr), "ankle_spacing_m": round((fl - fr).length, 4),
             "ankle_lateral_spacing_m": round(abs(fl.x - fr.x), 4),
             "left_ankle_ahead_of_right_m": round(float(fr.y - fl.y), 4),     # the stance's fore-aft stagger
             "shield_low_vertex_m": r3(low), "shield_low_above_ground_mm": round(float(low[2] - b1.GROUND_Z) * 1000, 1),
             "shield_low_ahead_of_ankles_m": round(float(mid.y - low[1]), 4),
             "shield_low_ahead_of_left_ankle_m": round(float(fl.y - low[1]), 4),
             "shield_low_left_of_ankles_m": round(float(low[0] - mid.x), 4),
             "shield_low_left_of_left_ankle_m": round(float(low[0] - fl.x), 4),
             "shield_front_ahead_of_ankles_m": round(float(mid.y - front[1]), 4), "screen": {}}
    for v in ("side_left", "side_right"):
        w, h = sizes[v]

        def px(p):
            x, y, _z = world_to_camera_view(ctx.scene, cams[v], mw @ Vector(p))
            return [round(x * w, 1), round((1 - y) * h, 1)]

        entry["screen"][v] = {"ankle_mid": px(mid), "ankle_l": px(fl), "ankle_r": px(fr),
                              "shield_low": px((float(low[0]), float(low[1]), float(low[2]))),
                              "ground": px((mid.x, mid.y, b1.GROUND_Z))}
    return entry


def summary(phases):
    def travel(key):
        arr = np.array([p[key] for p in phases])
        d = np.abs(arr - arr[0]).max(axis=0)
        steps = np.linalg.norm(np.diff(arr, axis=0), axis=1)
        return {"max_abs_dx_dy_dz_m": [round(float(v), 4) for v in d], "max_step_mm": round(float(steps.max()) * 1000, 2)}

    at = (1, 8, 12, 22, 32)
    return {"ankle_l_travel": travel("ankle_l_m"), "ankle_r_travel": travel("ankle_r_m"),
            "ankle_spacing_m_first_last": [phases[0]["ankle_spacing_m"], phases[-1]["ankle_spacing_m"]],
            "ankle_lateral_spacing_m_first_last": [phases[0]["ankle_lateral_spacing_m"], phases[-1]["ankle_lateral_spacing_m"]],
            "left_ankle_ahead_of_right_m_first_last": [phases[0]["left_ankle_ahead_of_right_m"], phases[-1]["left_ankle_ahead_of_right_m"]],
            "shield_low_ahead_of_ankles_m_at": {str(p): phases[p - 1]["shield_low_ahead_of_ankles_m"] for p in at},
            "shield_low_ahead_of_left_ankle_m_at": {str(p): phases[p - 1]["shield_low_ahead_of_left_ankle_m"] for p in at},
            "shield_low_left_of_left_ankle_m_at": {str(p): phases[p - 1]["shield_low_left_of_left_ankle_m"] for p in at},
            "shield_low_left_of_ankles_m_at": {str(p): phases[p - 1]["shield_low_left_of_ankles_m"] for p in at},
            "shield_low_above_ground_mm_at": {str(p): phases[p - 1]["shield_low_above_ground_mm"] for p in at}}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    ctx = b1.Ctx()
    b2.attach_spear_to_palm(ctx)
    b1.setup_render(ctx, transparent=False)
    world = ctx.scene.world or bpy.data.worlds.new("Preview_World")
    ctx.scene.world = world
    world.color = (0.30, 0.31, 0.33)
    if ctx.ground:
        ctx.ground.hide_render = False
    ctx.turntable.rotation_euler.z = 0.0
    bpy.context.view_layer.update()

    loaded = {v: load(v) for v in VERSIONS}
    cams = {v: gk.aim_camera(gk.ensure_camera(f"Preview_{v}"), (0.0, 0.0, 1.0), d, 3.0) for v, d in VIEWS.items()}
    bpy.context.view_layer.update()          # the cameras' matrix_world follows the aim only after an update
    axes = {v: b1._axes(c) for v, c in cams.items()}

    # one fitted canvas per view, over both versions and all 32 phases
    bounds = {v: [math.inf, -math.inf, math.inf, -math.inf] for v in VIEWS}
    for poses, mats, _src in loaded.values():
        hook = b2.PhaseObjects(ctx, {ctx.props[b2.SHIELD]: mats})
        for i, pose in enumerate(poses):
            b1.apply_pose(ctx, pose)
            hook(i)
            pts = b1._body_points(ctx)
            for v, (right, up) in axes.items():
                u, w_ = pts @ right, pts @ up
                b = bounds[v]
                b[0], b[1] = min(b[0], u.min()), max(b[1], u.max())
                b[2], b[3] = min(b[2], w_.min()), max(b[3], w_.max())
        hook.restore()
    sizes = {}
    for v, b in bounds.items():
        right, up = axes[v]
        w = int(math.ceil((b[1] - b[0] + 2 * MARGIN) * PPM / 2) * 2)
        h = int(math.ceil((b[3] - b[2] + 2 * MARGIN) * PPM / 2) * 2)
        target = Vector(right * 0.5 * (b[0] + b[1]) + up * 0.5 * (b[2] + b[3]))
        gk.aim_camera(cams[v], target, VIEWS[v], max(w, h) / PPM)
        sizes[v] = (w, h)
    bpy.context.view_layer.update()
    print("## canvas", json.dumps(sizes), flush=True)

    report = {"blend": bpy.data.filepath, "blender": bpy.app.version_string, "px_per_m": PPM,
              "views": {v: {"size": list(sizes[v]), "look_direction": list(VIEWS[v])} for v in VIEWS},
              "versions": {}}
    for version, (poses, mats, src) in loaded.items():
        (out / version).mkdir(exist_ok=True)
        hook = b2.PhaseObjects(ctx, {ctx.props[b2.SHIELD]: mats})
        phases = []
        for i, pose in enumerate(poses):
            b1.apply_pose(ctx, pose)
            hook(i)
            phases.append(measure(ctx, cams, sizes))
            for v in VIEWS:
                gk.render_png(cams[v], out / version / f"{v}_{i + 1:02d}.png", sizes[v])
            if i % 8 == 0:
                print(f"## {version} phase {i + 1}", flush=True)
        hook.restore()
        report["versions"][version] = {"source": src, "phases": phases, "summary": summary(phases)}
        print(f"## {version} summary", json.dumps(report["versions"][version]["summary"]), flush=True)
    (out / "metrics.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## done", out, flush=True)


if __name__ == "__main__":
    main()
