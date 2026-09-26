"""Check the integration recipes of README.md ("Integration") on any file with the base's rig; nothing is
saved except this folder's integration_check.json.

  blender --background -t 2 --factory-startup --python-exit-code 1 <.blend> \
      --python <this folder>/check_integration.py -- --tag <name> [--sprite-steps] [--full A ...] \
      [--phases B ...] [--all-actions]

Installs the skirt when the file has none (and checks that install kept the rig's pose and action),
runs skirt_rig.verify(rig) (the reference poses), solves one reference pose at all eight facings (the
unit turned about the vertical axis), then bakes the named actions (--full: filtered, --phases:
filtered=False) and verifies each; --all-actions verifies every action of the rig as it is.
--sprite-steps (on the base) poses reference phases the way render_sprites.py does, after the install:
b1.Ctx(), b2.attach_spear_to_palm, the pose from the B2 JSON through b1.apply_pose, then solve; it only
imports hoplite-actions' b1_common and b2_common.
"""

import json
import math
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Quaternion  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sf_lib as sf  # noqa: E402
import skirt_rig as sr  # noqa: E402

ARGS = sf.script_args()
TAG = ARGS[ARGS.index("--tag") + 1]
FACING_POSE = "death_back frame 20"


def listed(flag):
    if flag not in ARGS:
        return []
    out = []
    for a in ARGS[ARGS.index(flag) + 1:]:
        if a.startswith("--"):
            break
        out.append(a)
    return out


def pose_channels(rig):
    return np.array([list(pb.location) + list(pb.rotation_quaternion) + list(pb.scale)
                     for pb in rig.pose.bones if not pb.name.startswith(sr.PREFIX)])


def sprite_steps(ref):
    """The reference phases posed as render_sprites.py poses them, then solved; errors per facing."""
    from mathutils import Vector
    sys.path.insert(0, str(sf.ART / "hoplite/actions"))
    import b1_common as b1
    import b2_common as b2
    ctx = b1.Ctx()
    body = bpy.data.objects[b1.SKIRT_MESH]
    out = {"ctx_skirt_mask_matches_body": len(ctx.solid[body.name]) == len(body.data.vertices)}
    b2.attach_spear_to_palm(ctx)
    for p in ref["poses"]:
        state, frame = p["state"], p["frame"]
        file_name, action, _loop = sf.STATES[state]
        path = sf.B2_DIR / file_name
        act = json.loads(path.read_text(encoding="utf-8"))["actions"][action]
        i = [int(round(f)) for f in act["frames"]].index(frame)
        pose = {}
        for n in b1.BODY:
            q = Quaternion(act["rotation_quaternion"][n][i])
            q.normalize()
            pose[n] = (q, Vector(act["location"][n][i]) if n in act["location"] else Vector((0.0, 0.0, 0.0)))
        row = {"json_sha256": sf.sha256(path)[:12]}
        for facing in (0, 3, 6):
            ctx.turntable.rotation_euler.z = b1.facing_turn(facing)
            b1.apply_pose(ctx, pose)
            sr.solve(ctx.rig)
            row[f"facing_{facing}"] = sr.pose_error(sr.capture(ctx.rig), p["skirt"])
        out[p["name"]] = row
    ctx.turntable.rotation_euler.z = 0.0
    return out


def main():
    t0 = time.time()
    rig = bpy.data.objects[sf.RIG]
    rep = {"file": sf.rel(bpy.data.filepath), "blender": bpy.app.version_string}
    if not any(b.name.startswith(sr.PREFIX) for b in rig.data.bones):
        ad = rig.animation_data
        action = ad.action if ad else None
        before = pose_channels(rig)
        ts = time.time()
        sr.install(rig)
        rep["install"] = {"seconds": round(time.time() - ts, 1),
                          "pose_kept_max_diff": float(np.abs(pose_channels(rig) - before).max()),
                          "action_kept": (rig.animation_data.action if rig.animation_data else None) == action,
                          "body_vertices": len(bpy.data.objects[sf.BODY].data.vertices)}
    held = pose_channels(rig)
    ts = time.time()
    rep["verify"] = sr.verify(rig)
    rep["verify"]["seconds"] = round(time.time() - ts, 1)
    rep["verify_left_pose_max_diff"] = float(np.abs(pose_channels(rig) - held).max())

    ref = json.loads(sr.REFERENCE.read_text(encoding="utf-8"))
    if "--sprite-steps" in ARGS:
        rep["sprite_steps"] = sprite_steps(ref)
        sf.log(TAG, "sprite steps", json.dumps(rep["sprite_steps"]))

    # facings: the unit turned about the vertical axis (its turntable parent) solves the same
    pose = next(p for p in ref["poses"] if p["name"] == FACING_POSE)
    turntable = bpy.data.objects.get(sf.HEIGHT) or rig
    turn0 = turntable.rotation_euler.z
    if rig.animation_data:
        rig.animation_data.action = None
    for n, row in zip(ref["bones"], pose["body"]):
        pb = rig.pose.bones[n]
        pb.rotation_quaternion, pb.location = Quaternion(row[:4]), row[4:7]
    solved = []
    for k in range(8):
        turntable.rotation_euler.z = turn0 + math.radians(45.0 * k)
        sr.solve(rig)
        solved.append(sr.capture(rig))
    turntable.rotation_euler.z = turn0
    bpy.context.view_layer.update()
    rep["facings"] = {"pose": FACING_POSE, "turned": turntable.name,
                      "max_error_vs_facing_0": max(sr.pose_error(s, solved[0]) for s in solved),
                      "max_error_vs_reference": max(sr.pose_error(s, pose["skirt"]) for s in solved)}

    rep["actions"] = {}
    for name, filtered in [(n, True) for n in listed("--full")] + [(n, False) for n in listed("--phases")]:
        action = bpy.data.actions[name]
        ts = time.time()
        frames = sr.bake(rig, action, filtered=filtered)
        baked = round(time.time() - ts, 1)
        ts = time.time()
        r = sr.verify(rig, action)
        r.update({"bake_frames": frames, "bake_seconds": baked, "verify_seconds": round(time.time() - ts, 1)})
        rep["actions"][name] = r
        sf.log(TAG, name, json.dumps(r))
    if "--all-actions" in ARGS:
        slot_id = "OB" + rig.name
        for action in bpy.data.actions:
            if action.slots and action.slots[0].identifier == slot_id and action.name not in rep["actions"]:
                rep["actions"][action.name] = sr.verify(rig, action)
                sf.log(TAG, action.name, json.dumps(rep["actions"][action.name]))
    rep["ok"] = bool(rep["verify"]["ok"] and all(a["ok"] for a in rep["actions"].values())
                     and rep["facings"]["max_error_vs_facing_0"] <= sr.TOLERANCE)
    rep["seconds"] = round(time.time() - t0, 1)
    path = sf.HERE / "integration_check.json"
    allrep = sf.load_json(path) if path.exists() else {}
    allrep[TAG] = rep
    sf.write_json(path, allrep)
    sf.log(TAG, json.dumps({k: v for k, v in rep.items() if k != "actions"}))
    assert rep["ok"], "integration check failed"


main()
