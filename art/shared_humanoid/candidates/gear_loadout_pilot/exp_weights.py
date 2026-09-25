"""Weight transfer onto a new armour mesh + Mask hiding vs deleting faces (approved blend as input).

Writes out/weights/weights_report.json. Nothing is saved over the input.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "tools"))  # art/tools holds gear_kit.py
import gear_kit as gk  # noqa: E402

OUT = HERE / "out" / "weights"
OUT.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
rig = bpy.data.objects[gk.RIG_NAME]
O = bpy.data.objects
body, legs, arms = O["Male_Peasant_Body"], O["Male_Peasant_Legs"], O["Male_Peasant_Arms"]
ACTIONS = [(bpy.data.actions[n], last) for n, last in (
    ("Byzantine_Spear_Guard_Idle", 60), ("Byzantine_Walk_Carry", 32), ("Byzantine_Spear_Underarm_Thrust", 36))]
standing = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
for name in ("Byzantine_Quilted_Cuirass",):
    gk.set_visible(O[name], False)
report = {}


def log(*a):
    print("##", *a, flush=True)


def restore():
    rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.matrix_basis = standing[pb.name]
    bpy.context.view_layer.update()


def strain_detail(obj, rest_co, frames_co, labels):
    """Max strain, where (armature-space rest midpoint), when, and the 99th percentile."""
    edges = np.array([tuple(e.vertices) for e in obj.data.edges])
    inv = np.array(rig.matrix_world.inverted())
    arm = lambda co: co @ inv[:3, :3].T + inv[:3, 3]  # noqa: E731
    r = arm(rest_co)
    rest = np.linalg.norm(r[edges[:, 0]] - r[edges[:, 1]], axis=1)
    best, where, when, p99 = 0.0, None, None, 0.0
    for co, label in zip(frames_co, labels):
        c = arm(co)
        s = np.abs(np.linalg.norm(c[edges[:, 0]] - c[edges[:, 1]], axis=1) / np.maximum(rest, 1e-9) - 1.0)
        p99 = max(p99, float(np.percentile(s, 99)))
        i = int(s.argmax())
        if s[i] > best:
            best, when = float(s[i]), label
            where = [round(float(x), 3) for x in (r[edges[i, 0]] + r[edges[i, 1]]) / 2]
    return {"max": round(best, 4), "p99": round(p99, 4), "at_rest_arm_xyz": where, "frame": when}


def sample(obj):
    """Evaluated world vertices at rest, standing and every action frame."""
    gk.rest_pose(rig, True)
    rest, _ = gk.world_mesh(obj)
    gk.rest_pose(rig, False)
    cos, labels = [], []
    for action, last in ACTIONS:
        gk.play(rig, action)
        for f in range(last + 1):
            scene.frame_set(f)
            cos.append(gk.world_mesh(obj)[0])
            labels.append(f"{action.name.split('_')[2]} f{f}")
    restore()
    return rest, cos, labels


def overlaps(garment, others):
    """Intersecting triangle pairs at rest, standing and the per-action maximum."""
    out = {}
    for tag, setup in (("rest", lambda: gk.rest_pose(rig, True)), ("standing", lambda: gk.rest_pose(rig, False))):
        setup()
        t = gk.FrameTrees()
        out[tag] = {o.name: t.overlap(garment, o) for o in others}
    gk.rest_pose(rig, False)
    for action, last in ACTIONS:
        gk.play(rig, action)
        peak = {o.name: [0, None] for o in others}
        for f in range(last + 1):
            scene.frame_set(f)
            t = gk.FrameTrees()
            for o in others:
                n = t.overlap(garment, o)
                if n > peak[o.name][0]:
                    peak[o.name] = [n, f]
        out[action.name.split("_")[2]] = peak
    restore()
    return out


# ---- the garment (rest pose, tube topology shrink-wrapped 12 mm outside tunic and legs)
t0 = time.time()
gk.rest_pose(rig, True)
base = gk.shell_garment("Exp_Hauberk", [body, legs], rig, (0.80, 1.34))
gk.rest_pose(rig, False)
report["garment"] = {"verts": len(base.data.vertices), "faces": len(base.data.polygons), "build_s": round(time.time() - t0, 2)}
log("garment", report["garment"])

# body reference: the covered part of the body mesh, same strain metric
covered = gk.covered_vertices(body, base, reach=0.04, erode=0)
body_rest, body_cos, labels = sample(body)
edges_cov = [e.index for e in body.data.edges if e.vertices[0] in covered and e.vertices[1] in covered]
tmp_mesh = bpy.data.meshes.new("cov_edges")
cov_obj = bpy.data.objects.new("cov_edges", tmp_mesh)
be = np.array([tuple(body.data.edges[i].vertices) for i in edges_cov])


def edge_strain_subset(rest_co, cos, edges):
    inv = np.array(rig.matrix_world.inverted())
    arm = lambda co: co @ inv[:3, :3].T + inv[:3, 3]  # noqa: E731
    r = arm(rest_co)
    rest = np.linalg.norm(r[edges[:, 0]] - r[edges[:, 1]], axis=1)
    worst, p99 = 0.0, 0.0
    for co in cos:
        c = arm(co)
        s = np.abs(np.linalg.norm(c[edges[:, 0]] - c[edges[:, 1]], axis=1) / np.maximum(rest, 1e-9) - 1.0)
        worst, p99 = max(worst, float(s.max())), max(p99, float(np.percentile(s, 99)))
    return {"max": round(worst, 4), "p99": round(p99, 4)}


report["body_reference_strain_under_garment"] = edge_strain_subset(body_rest, body_cos, be)
log("body's own strain in the covered region", report["body_reference_strain_under_garment"])

# ---- weight transfer variants
variants = {}
for mapping in ("POLYINTERP_NEAREST", "NEAREST", "POLYINTERP_VNORPROJ"):
    g = base.copy()
    g.data = base.data.copy()
    g.name = f"Exp_Hauberk_{mapping}"
    scene.collection.objects.link(g)
    t = time.time()
    most, worst = gk.transfer_weights(g, [body, legs, arms], mapping, 4)
    gk.ensure_skinned(g, rig)
    t_transfer = time.time() - t
    rest, cos, labels = sample(g)
    variants[mapping] = {"transfer_s": round(t_transfer, 2), "max_influences": most,
                         "max_weight_sum_error": round(worst, 7),
                         "strain": strain_detail(g, rest, cos, labels),
                         "overlaps_mask_off": overlaps(g, [body, legs, arms])}
    gk.set_visible(g, False)
    log(mapping, json.dumps(variants[mapping]))
report["variants"] = variants

# automatic (heat) weights as a baseline
g = base.copy()
g.data = base.data.copy()
g.name = "Exp_Hauberk_AUTO"
scene.collection.objects.link(g)
world = rig.matrix_world.copy()
g.parent = None
g.matrix_world = world          # keep the rest-shape world placement before parent_set recomputes the inverse
vl = bpy.context.view_layer
for o in vl.objects:
    o.select_set(False)
g.select_set(True)
rig.select_set(True)
vl.objects.active = rig
t = time.time()
try:
    res = bpy.ops.object.parent_set(type="ARMATURE_AUTO")
except Exception as e:  # noqa: BLE001
    res = f"error {e}"
gk.rest_pose(rig, False)
auto = {"result": str(res), "s": round(time.time() - t, 2)}
if g.vertex_groups:
    most, worst = gk.influence_stats(g)
    rest, cos, labels = sample(g)
    auto.update({"max_influences": most, "max_weight_sum_error": round(worst, 7),
                 "strain": strain_detail(g, rest, cos, labels), "overlaps_mask_off": overlaps(g, [body, legs, arms])})
report["automatic_weights_baseline"] = auto
gk.set_visible(g, False)
log("ARMATURE_AUTO", json.dumps(auto))

# ---- Mask vs delete, on the POLYINTERP_NEAREST garment
g = O["Exp_Hauberk_POLYINTERP_NEAREST"]
gk.set_visible(g, True)
covered = gk.covered_vertices(body, g, reach=0.04, erode=1)
mask = gk.create_hide_region(body, "torso_under_hauberk", covered)
mask.show_viewport = mask.show_render = True
masked_faces = len(body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh().polygons)
body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
with_mask = overlaps(g, [body])
# deleting the same faces on a copy
cut = body.copy()
cut.data = body.data.copy()
cut.name = "Exp_Body_faces_deleted"
scene.collection.objects.link(cut)
for m in list(cut.modifiers):
    if m.type == "MASK":
        cut.modifiers.remove(m)
bm = bmesh.new()
bm.from_mesh(cut.data)
bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.verts[i] for i in covered], context="VERTS")
bm.to_mesh(cut.data)
bm.free()
with_delete = overlaps(g, [cut])
gk.set_visible(body, True)
mask.show_viewport = mask.show_render = False
without = overlaps(g, [body])
# is the masked body still skinned identically? compare surviving vertices through the thrust
mask.show_viewport = mask.show_render = True
gk.play(rig, ACTIONS[2][0])
diff = 0.0
keep = [i for i in range(len(body.data.vertices)) if i not in covered]
for f in (0, 12, 17, 24):
    scene.frame_set(f)
    mask.show_viewport = False
    bpy.context.view_layer.update()
    full, _ = gk.world_mesh(body)
    mask.show_viewport = True
    bpy.context.view_layer.update()
    part, _ = gk.world_mesh(body)
    diff = max(diff, float(np.abs(full[keep] - part).max()))
restore()
report["mask_vs_delete"] = {
    "body_faces_total": len(body.data.polygons), "body_faces_with_mask": masked_faces,
    "body_faces_after_delete": len(cut.data.polygons), "hidden_vertices": len(covered),
    "overlaps_without_hiding": without, "overlaps_with_mask": with_mask, "overlaps_with_deleted_faces": with_delete,
    "masked_body_vertex_error_vs_unmasked_m": diff,
}
log("mask vs delete", json.dumps(report["mask_vs_delete"]))
(OUT / "weights_report.json").write_text(json.dumps(report, indent=1))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "weights_experiment.blend"), copy=True)
log("done", round(time.time() - t0, 1), "s")
