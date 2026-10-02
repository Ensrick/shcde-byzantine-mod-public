"""30-degree ladder fit and restored within-cycle rise; headless review only.

Use atlas_clip arguments. --before reproduces the installed height-flattening
recipe; --two-rungs unrolls the source cycle twice for a fixed-camera review.
The source model and accepted twelve-pose motion are never saved or modified.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "round2"))
import common as source
from common import bpy, b1, b2, Matrix, Vector, HOPLITE, sha

spec = importlib.util.spec_from_file_location("ladder_r3_atlas_clip", HOPLITE / "review/tools/atlas_clip.py")
clip = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clip)
BEFORE = "--before" in sys.argv
TWO = "--two-rungs" in sys.argv
SIDE = "--true-side" in sys.argv
for flag in ("--before", "--two-rungs", "--true-side"):
    if flag in sys.argv:
        sys.argv.remove(flag)
STATE = {}
old_attach = clip.b2.attach_spear_to_palm
old_apply = b1.apply_pose
old_load = clip.rs.load_block
old_setup = clip.rs.setup_render
old_render = clip.rs.render_to


def attach(ctx, height=None):
    saved = {n: q.copy() for n, q in ctx.finger_pose.items()}
    result = old_attach(ctx, height)
    ctx.finger_pose = saved
    if STATE:
        return result
    source.stow(ctx)
    guide = source.guide(ctx)
    # Keep the preview ladder fixed while the body progresses along its rungs.
    guide_world = guide.matrix_world.copy()
    guide.parent = ctx.turntable
    guide.matrix_world = guide_world
    assert ctx.rig.parent == ctx.turntable, "unexpected parent: do not tilt an unidentified hierarchy"
    original_basis = ctx.rig.matrix_basis.copy()
    STATE.update(ctx=ctx, guide=guide, fingers={n: q.copy() for n, q in saved.items()}, original_basis=original_basis,
                 rig_location=ctx.rig.location.copy(), records=[], seen=set())
    old_apply(ctx, source.poses()[1])
    STATE["start_z"] = (ctx.rig.matrix_world @ ctx.rig.pose.bones["pelvis"].head).z
    if not BEFORE:
        anchor = Vector((0.0, -0.2, 0.0))
        tilt = bpy.data.objects.new("Hoplite_Ladder_Lean_30deg_REVIEW", None)
        ctx.scene.collection.objects.link(tilt)
        tilt.parent = ctx.turntable
        tilt.matrix_basis = (Matrix.Translation(anchor) @ Matrix.Rotation(math.radians(30), 4, "X") @
                            Matrix.Translation(-anchor))
        ctx.rig.parent = tilt
        ctx.rig.matrix_parent_inverse = Matrix.Identity(4)
        ctx.rig.matrix_basis = original_basis
        guide_basis = guide.matrix_basis.copy()
        guide.parent = tilt
        guide.matrix_parent_inverse = Matrix.Identity(4)
        guide.matrix_basis = guide_basis
        STATE["tilt"] = tilt
    bpy.context.view_layer.update()
    return result


def apply(ctx, pose):
    if STATE:
        ctx.rig.location = STATE["rig_location"].copy()
    old_apply(ctx, pose)
    if BEFORE and STATE:
        rise = (ctx.rig.matrix_world @ ctx.rig.pose.bones["pelvis"].head).z - STATE["start_z"]
        ctx.rig.location.z -= rise
        # Preview the native step at the rung boundary, rather than implying
        # that the installed unit never changes height at all.
        ctx.rig.location.z += round(pose["root"][1].z / 0.3) * 0.3
        bpy.context.view_layer.update()


def load(cfg, block):
    poses, metadata, extras = old_load(cfg, block)
    if TWO:
        expanded = {}
        for cycle in range(2):
            for phase, pose in poses.items():
                p = {n: (q.copy(), loc.copy()) for n, (q, loc) in pose.items()}
                p["root"][1].z += cycle * 0.3
                expanded[phase + cycle * 12] = p
        poses = expanded
    return poses, metadata, extras


def setup(cfg, samples):
    old_setup(cfg, samples)
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    assert any(device.use for device in prefs.devices), "OptiX unavailable"
    bpy.context.scene.cycles.device = "GPU"


def render(path):
    ctx = STATE["ctx"]
    # atlas_clip's ordinary game camera remains stationary; no ascent-follow camera.
    if SIDE:
        camera = ctx.scene.camera
        focus = Vector((0.0, 0.0, 1.45))
        camera.location = focus + Vector((0, -4, 0))
        camera.rotation_euler = (focus - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = 3.6
        ctx.scene.render.resolution_x, ctx.scene.render.resolution_y = 640, 800
        bpy.context.view_layer.update()
    for n, q in STATE["fingers"].items():
        got = ctx.rig.pose.bones[n].rotation_quaternion
        error = min((got - q).magnitude, (got + q).magnitude)
        assert error < 1e-7, (n, error, list(got), list(q))
    lengths = max(abs((p.tail - p.head).length - p.bone.length) for p in ctx.rig.pose.bones)
    assert lengths < 1e-6, lengths
    key = Path(path).stem
    if not key.endswith("_raw_m") and key not in STATE["seen"]:
        STATE["seen"].add(key)
        pelvis = ctx.rig.matrix_world @ ctx.rig.pose.bones["pelvis"].head
        rail = STATE["guide"].matrix_world.to_3x3() @ Vector((0, 0, 1))
        STATE["records"].append({"key": key, "pelvis_world_m": list(pelvis),
            "rail_from_vertical_deg": math.degrees(rail.angle(Vector((0, 0, 1)))),
            "deform_length_error_m": lengths, "saved_fingers_exact": True})
    return old_render(path)


clip.b2.attach_spear_to_palm = attach
b1.apply_pose = apply
clip.rs.load_block = load
clip.rs.setup_render = setup
clip.rs.render_to = render
clip.main()
out = Path(sys.argv[sys.argv.index("--out") + 1])
report = json.loads((out / "clip.json").read_text())
report['render']['device'] = 'GPU (OptiX)'
report["ladder_fit"] = {"lean_from_vertical_deg": 0 if BEFORE else 30,
    "within_cycle_rise": "removed (installed defect)" if BEFORE else "source rise retained",
    "camera": "fixed true side" if SIDE else "fixed game projection; no following ascent",
    "two_rungs": TWO, "preview_ms_per_pose": 200,
    "source_action_sha256": sha(HERE.parent / "round2/climb.json"),
    "records": STATE["records"],
    "status": "3D review only; no atlas export or game install; full game-ladder projection fit pending"}
(out / "clip.json").write_text(json.dumps(report, indent=2) + "\n")
