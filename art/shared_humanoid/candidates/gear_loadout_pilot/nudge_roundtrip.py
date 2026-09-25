"""Adjust-in-Blender round trip for attachment nudges, run as four separate headless processes.

  build      <approved spearman.blend>  -> out/nudge/adjust_me.blend (+ SOCKET marker, nudges.json)
  drag       <adjust_me.blend>          -> simulates the author dragging the marker (or the prop)
                                            in world space and saving: *_marker_moved.blend,
                                            *_prop_moved.blend, drag_expected.json
  writeback  <edited .blend> <variant>  -> nudges_<variant>.json (the headless write-back)
  rebuild    <approved spearman.blend> <variant> -> rebuild from JSON, compare, roundtrip_<variant>.json

Usage: blender --background -t 2 --factory-startup <blend> --python nudge_roundtrip.py -- <mode> [variant]
"""
import json
import math
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("SHCDE_REPO", Path(__file__).resolve().parents[4]))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "art" / "tools"))
import attachment_nudge as an  # noqa: E402
import attachment_sockets as sockets  # noqa: E402   (Sol's module, imported read-only)

OUT = HERE / "out" / "nudge"
OUT.mkdir(parents=True, exist_ok=True)
ANATOMY = json.loads((REPO / "art/hoplite/shared_spearman/anatomy_map.json").read_text(encoding="utf-8"))
FRAMES = sockets.load_manifest(REPO / "art/shared_humanoid/candidates/attachment_socket_pilot/attachment_frames.json")
ITEM = "spear"
args = sys.argv[sys.argv.index("--") + 1:]
mode = args[0]
rig = bpy.data.objects[ANATOMY["rig"]]
scene = bpy.context.scene


def log(*a):
    print("##", *a, flush=True)


if mode == "build":
    nudges = an.new_nudge_file()
    nudges["nudges"][ITEM] = an.zero_nudge("right_palm_shaft_grip", "spear_main_grip")
    an.save_nudges(nudges, OUT / "nudges.json")
    coll = bpy.data.collections.new("ADJUST HERE - drag SOCKET empties, then run writeback")
    scene.collection.children.link(coll)
    spear = bpy.data.objects[FRAMES["prop_sockets"]["spear_main_grip"]["object"]]
    marker = an.attach_with_nudge(sockets, rig, spear, FRAMES, ANATOMY, nudges, ITEM, coll)
    marker.empty_display_size = 0.12
    base = an.bone_local_of(marker, rig)
    err = an.frame_error(base, an.local_matrix(FRAMES["body_sockets"]["right_palm_shaft_grip"]))
    log(f"built: marker {marker.name} matches Sol's socket: {err[0] * 1000:.6f} mm, {err[1]:.6f} deg")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "adjust_me.blend"), copy=True)

elif mode == "drag":
    marker = next(o for o in bpy.data.objects if o.get("nudge_item") == ITEM and o.type == "EMPTY")
    spear = next(o for o in bpy.data.objects if o.get("nudge_item") == ITEM and o.type == "MESH")
    prop_entry = FRAMES["prop_sockets"]["spear_main_grip"]
    # the author's drag, in WORLD axes around the object's grip point (G and R in the viewport)
    move = Vector((0.021, -0.013, 0.008))
    turn = Matrix.Rotation(math.radians(6.0), 4, "X") @ Matrix.Rotation(math.radians(-4.0), 4, "Z")
    expected = {}
    original = {o.name: o.matrix_basis.copy() for o in (marker, spear)}
    for variant, obj in (("marker", marker), ("prop", spear)):
        for o in (marker, spear):
            o.matrix_basis = original[o.name]
        bpy.context.view_layer.update()
        pivot = (obj.matrix_world @ an.local_matrix(prop_entry)).translation if variant == "prop" \
            else obj.matrix_world.translation.copy()
        requested = Matrix.Translation(pivot + move) @ turn @ Matrix.Translation(-pivot) @ obj.matrix_world
        obj.matrix_world = requested
        bpy.context.view_layer.update()
        actual = obj.matrix_world.copy()
        setter = an.frame_error(requested, actual)
        if variant == "prop":
            local = an.prop_grip_local(obj, rig, "hand_r", prop_entry)
        else:
            local = an.bone_local_of(obj, rig)
        grip_world = (actual @ an.local_matrix(prop_entry)) if variant == "prop" else actual
        expected[variant] = an.frame_entry(local, 12)
        expected[variant]["grip_world_standing"] = [list(r) for r in grip_world]
        expected[variant]["setter_loss_mm_deg"] = [setter[0] * 1000, setter[1]]
        expected[variant]["stored_scale"] = list(obj.matrix_basis.to_scale())
        g_req = (requested @ an.local_matrix(prop_entry)).translation if variant == "prop" else requested.translation
        expected[variant]["grip_point_moved_by_setter_mm"] = (g_req - grip_world.translation).length * 1000
        log(f"   grip point: requested vs stored by Blender {(g_req - grip_world.translation).length * 1000:.2f} mm")
        log(f"drag {variant}: world move {tuple(round(v * 100, 2) for v in move)} cm, turn X+6 Z-4 deg; "
            f"Blender stored it with {setter[0] * 1000:.4f} mm / {setter[1]:.4f} deg loss and local scale "
            f"{tuple(round(v, 5) for v in obj.matrix_basis.to_scale())} (rig shear)")
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"adjust_me_{variant}_moved.blend"), copy=True)
    (OUT / "drag_expected.json").write_text(json.dumps(expected, indent=1))

elif mode == "writeback":
    variant = args[1]
    nudges = an.load_nudges(OUT / "nudges.json")
    src = next(o for o in bpy.data.objects if o.get("nudge_item") == ITEM
               and o.type == ("EMPTY" if variant == "marker" else "MESH"))
    entry, local = an.writeback_nudge(rig, FRAMES, ANATOMY, nudges, ITEM, src)
    an.save_nudges(nudges, OUT / f"nudges_{variant}.json")
    log(f"writeback from {src.name}: {an.describe(entry)}")

elif mode == "rebuild":
    variant = args[1]
    nudges = an.load_nudges(OUT / f"nudges_{variant}.json")
    exp = json.loads((OUT / "drag_expected.json").read_text())[variant]
    expected_local = an.local_matrix(exp)
    coll = bpy.data.collections.new("rebuilt")
    scene.collection.children.link(coll)
    spear = bpy.data.objects[FRAMES["prop_sockets"]["spear_main_grip"]["object"]]
    marker = an.attach_with_nudge(sockets, rig, spear, FRAMES, ANATOMY, nudges, ITEM, coll)
    rebuilt_local = an.bone_local_of(marker, rig)
    implied = an.bone_local_of(spear, rig) @ an.local_matrix(FRAMES["prop_sockets"]["spear_main_grip"])
    e_marker = an.frame_error(rebuilt_local, expected_local)
    e_prop = an.frame_error(implied, expected_local)
    grip_now = sockets.prop_socket_world(spear, FRAMES["prop_sockets"]["spear_main_grip"])
    grip_then = Matrix(exp["grip_world_standing"])
    e_world = an.frame_error(grip_now, grip_then)
    log(f"standing-pose world grip point vs the one in the edited file: {e_world[0] * 1000:.4f} mm, {e_world[1]:.4f} deg")
    worst = [0.0, 0.0]
    frames = 0
    for name, last in (("Byzantine_Spear_Guard_Idle", 60), ("Byzantine_Walk_Carry", 32),
                       ("Byzantine_Spear_Underarm_Thrust", 36)):
        act = bpy.data.actions[name]
        ad = rig.animation_data_create()
        ad.action, ad.action_slot = act, act.slots[0]
        for f in range(last + 1):
            scene.frame_set(f)
            frames += 1
            want = rig.matrix_world @ rig.pose.bones["hand_r"].matrix @ expected_local
            got = sockets.prop_socket_world(spear, FRAMES["prop_sockets"]["spear_main_grip"])
            d, a = sockets.frame_error(want, got)
            worst = [max(worst[0], d), max(worst[1], a)]
    rig.animation_data_clear()
    result = {"variant": variant, "nudge": an.describe(nudges["nudges"][ITEM]),
              "marker_vs_dragged_mm": e_marker[0] * 1000, "marker_vs_dragged_deg": e_marker[1],
              "prop_grip_vs_dragged_mm": e_prop[0] * 1000, "prop_grip_vs_dragged_deg": e_prop[1],
              "world_error_all_action_frames_mm": worst[0] * 1000, "world_error_all_action_frames_deg": worst[1],
              "frames_checked": frames, "setter_loss_at_drag_mm_deg": exp["setter_loss_mm_deg"],
              "standing_world_grip_vs_edited_file_mm": e_world[0] * 1000,
              "standing_world_grip_vs_edited_file_deg": e_world[1],
              "scale_blender_stored_on_drag": exp["stored_scale"]}
    (OUT / f"roundtrip_{variant}.json").write_text(json.dumps(result, indent=1))
    log("rebuild", json.dumps(result))
