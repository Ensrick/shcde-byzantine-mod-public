"""Look 2 (SENTINEL_LOOK=2, for the author's review; the in-game atlas keeps look 1 until the author's OK): the Sentinel's
quiver as a hip quiver.

The author (2026-09-27): "I was hoping to have the Sentinel's quiver on the hip instead of the back if that's more
historically accurate". Sol's quiver (build_sentinel.quiver) is an upright case 0.42 m tall and 0.18 m across, hung
from the pelvis a little behind his right hip, its arrows standing to his lower chest: from the back and the side it
reads as a quiver on his back. Here, at render time only (Sol's files are not touched):
- the case is slimmer and longer (0.11 m across, 0.47 m), Sol's own case and rim scaled to it, the three model
  arrows in its mouth;
- it hangs at his right hip, outside the thigh, its mouth forward and up by the hip and its foot back and out, so the
  fletchings show at his side (PLACE, found clear of his right arm, legs and coat over the walk, run, idle, rest and
  celebrate by quiver_place.py);
- a strap runs from the case over his left shoulder, skinned to his coat so it follows the body.
Placement is in the rig's rest pose, in armature space (-Y forward, +X his left, +Z up), and the case stays bone
parented to the pelvis, as Sol's does. build_shot.py's draw hand goes to the quiver from its frame, so the shot's
draw 1-2 and release 8 follow the new place.

  import hip_quiver; hip_quiver.install()      # (sentinel_gear.dress does this when SENTINEL_LOOK=2)
  hip_quiver.uninstall()                        # (sentinel_gear.undress)
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sentinel_gear as sg  # noqa: E402

QUIVER = "Sentinel_Hip_Quiver"
SOL = {"radius": 0.09, "bottom": -0.21, "mouth": 0.21}            # build_sentinel.quiver's case
CASE = {"radius": 0.055, "length": 0.47}                          # the slim case, mouth kept at Sol's local z 0.21
# the mouth's centre (rest pose, armature space) and the case's lean: forward (the mouth ahead of the foot) and in
# (the mouth nearer his side than the foot)
PLACE = {"mouth": (-0.26, -0.09, 1.05), "forward_deg": 35.0, "in_deg": 10.0}
# the strap (leather, sRGB colour): its path in the rest pose (armature space) from the case's upper end ("case",
# distance below the mouth) up across his front, over the top of his left shoulder and down across his back to the
# case's middle; between the case's ends it is laid on the outside of his coat (cast in from outside) and skinned
# to it, so it follows the body
STRAP = {"width": 0.035, "thick": 0.004, "lift": 0.006, "step": 0.015, "colour": (0.56, 0.42, 0.26)}  # (a pale
# leather, so it shows on his brown coat)
STRAP_PATH = [("case", 0.05), (-0.16, -0.16, 1.08), (0.0, -0.18, 1.22), (0.09, -0.13, 1.32), (0.11, -0.02, 1.41),
              (0.10, 0.12, 1.34), (0.0, 0.17, 1.18), (-0.16, 0.15, 1.00), ("case", 0.30)]
STRAP_ON = ("Byzantine_Quilted_Cuirass", "Male_Peasant_Body", "Byzantine_Mail_Gorget", "Byzantine_Padded_Sleeve_L")
STRAP_NAME = "Hip_Quiver_Strap"          # (not "Sentinel_...": the renders show or hide those per state; this is
                                          # worn like his coat, in every state)
_STATE = {}


def axis():
    f, i = math.radians(PLACE["forward_deg"]), math.radians(PLACE["in_deg"])
    return Vector((math.sin(i), -math.sin(f), math.cos(f) * math.cos(i))).normalized()


def case_frame():
    """The case's frame in the rest pose's armature space: local +Z up the case to the mouth (at local z 0.21, as
    Sol's), local +Y toward his front as near as the lean allows."""
    a = axis()
    rot = a.to_track_quat("Z", "Y").to_matrix().to_4x4()
    mouth = Vector(PLACE["mouth"])
    return Matrix.Translation(mouth - a * SOL["mouth"]) @ rot


def slim_mesh(obj):
    """The look-1 quiver (Sol's case with the model's arrows, sentinel_gear.use_quiver) made slim: the case's and the
    rim's vertices scaled across to CASE's radius and along to its length from the mouth, the arrows moved in with
    the scale across but kept their own size."""
    src = obj.data
    me = src.copy()
    k_r = CASE["radius"] / SOL["radius"]
    k_z = CASE["length"] / (SOL["mouth"] - SOL["bottom"])
    arrow_mats = {i for i, m in enumerate(me.materials) if m is not None and m.name.startswith("recurve_bow_")}
    bm = bmesh.new()
    bm.from_mesh(me)
    arrow_verts = {v for f in bm.faces if f.material_index in arrow_mats for v in f.verts}
    columns = [Vector((x, y, 0.0)) for (x, y), _tilt, _roll in sg.QUIVER_ARROWS]
    for v in bm.verts:
        if v in arrow_verts:
            # each arrow moved in toward the axis with the case, whole (not scaled): its column (use_quiver's place
            # for it, 45 mm or more from the others) is the nearest one to any of its points
            col = min(columns, key=lambda c: (v.co.x - c.x) ** 2 + (v.co.y - c.y) ** 2)
            v.co.x += col.x * (k_r - 1.0)
            v.co.y += col.y * (k_r - 1.0)
            continue
        v.co.x *= k_r
        v.co.y *= k_r
        v.co.z = SOL["mouth"] - (SOL["mouth"] - v.co.z) * k_z
    bm.to_mesh(me)
    bm.free()
    me.name = src.name                                    # (base.001: the identity renderer knows it by name)
    me["gear_model"] = sg.rb.KEY
    return me


def case_point(dist):
    """The point on the case's side toward his body, `dist` below the mouth (rest pose, armature space)."""
    a = axis()
    inward = Vector((1.0, 0.0, 0.0))
    inward = (inward - a * inward.dot(a)).normalized()
    return Vector(PLACE["mouth"]) - a * dist + inward * CASE["radius"]


def strap(rig):
    """The strap (STRAP_PATH) built in the rest pose (the rig at rest when called): laid on the outside of his coat,
    skinned to it (each vertex takes the weights of the coat's or body's nearest vertex; near the case, the pelvis),
    parented as the coat is. Returns the new object."""
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    W = rig.matrix_world.copy()
    Winv = W.inverted()
    coat = bpy.data.objects["Byzantine_Quilted_Cuirass"]
    deps = bpy.context.evaluated_depsgraph_get()
    co_all, tri_all, src = [], [], []
    for name in STRAP_ON:
        o = bpy.data.objects.get(name)
        if o is None:
            continue
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        base = sum(len(c) for c in co_all)
        co = [Winv @ (o.matrix_world @ v.co) for v in me.vertices]          # armature space
        co_all.append(co)
        tri_all.extend([tuple(base + i for i in t.vertices) for t in me.loop_triangles])
        # (weights come from the original mesh's vertices: the evaluated one keeps their order only without
        # topology modifiers, so the sleeve's solidified copy is skipped for weights)
        if len(me.vertices) == len(o.data.vertices):
            src.extend((o, i) for i in range(len(me.vertices)))
        else:
            src.extend((None, i) for i in range(len(me.vertices)))
        ev.to_mesh_clear()
    verts = [v for c in co_all for v in c]
    bvh = BVHTree.FromPolygons(verts, tri_all, all_triangles=True)
    kd = KDTree(len(verts))
    for i, v in enumerate(verts):
        if src[i][0] is not None:
            kd.insert(v, i)
    kd.balance()
    # the path: the key points, then every STRAP["step"] along the straight lines between them; the points after
    # the first key and before the last are laid on the outside of the body, cast in from outside
    keys = [case_point(k[1]) if k[0] == "case" else Vector(k) for k in STRAP_PATH]
    pts = []
    for p0, p1 in zip(keys, keys[1:]):
        n = max(1, int((p1 - p0).length / STRAP["step"]))
        pts.extend(p0.lerp(p1, i / n) for i in range(n))
    pts.append(keys[-1])
    first = int((keys[1] - keys[0]).length / STRAP["step"])
    last = len(pts) - 1 - int((keys[-1] - keys[-2]).length / STRAP["step"])
    laid, normals = [], []
    for i, p in enumerate(pts):
        centre = Vector((0.0, 0.0, min(p.z, 1.22)))                       # inside him at that height (the shoulders:
        out = (p - centre)                                               # from inside the upper chest)
        out.z *= 0.35 if p.z < 1.30 else 1.0
        out.normalize()
        hit = bvh.ray_cast(p + out * 0.35, -out, 0.7) if first <= i <= last else (None,)
        if hit[0] is not None:
            n = hit[1].normalized() if hit[1].dot(out) > 0.0 else -hit[1].normalized()   # (facing out)
            laid.append(hit[0] + n * STRAP["lift"])
            normals.append(n)
        else:
            laid.append(p.copy())
            normals.append(out)
    # over the coat's quilted rolls, not down into the grooves between them: each point is raised to the highest of
    # its neighbours within 45 mm (a strap pulled taut lies on the rolls' tops)
    raised = []
    for i, p in enumerate(laid):
        if not first <= i <= last:
            raised.append(p)
            continue
        near = range(max(first, i - 3), min(last, i + 3) + 1)
        up = max(0.0, max((laid[j] - p).dot(normals[i]) for j in near))
        raised.append(p + normals[i] * up)
    laid = raised
    # the band: a flat box along the path, its width across the path in the surface
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(laid):
        t = (laid[min(i + 1, len(laid) - 1)] - laid[max(i - 1, 0)]).normalized()
        n = (normals[i] - t * normals[i].dot(t)).normalized()
        w = t.cross(n).normalized()
        hw, ht = STRAP["width"] / 2.0, STRAP["thick"] / 2.0
        rings.append([bm.verts.new(p + w * sw * hw + n * sn * ht) for sw, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    for ring in (rings[0], rings[-1]):
        bm.faces.new(ring if ring is rings[-1] else list(reversed(ring)))
    me = bpy.data.meshes.new(STRAP_NAME + "_Mesh")
    to_local = coat.matrix_world.inverted() @ W
    bm.to_mesh(me)
    bm.free()
    me.transform(to_local)
    for p in me.polygons:
        p.use_smooth = False
    mat = bpy.data.materials.get(STRAP_NAME) or bpy.data.materials.new(STRAP_NAME)
    lin = tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in STRAP["colour"])
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.7
    mat.diffuse_color = (*lin, 1.0)
    mat.roughness = 0.7
    me.materials.append(mat)
    obj = bpy.data.objects.new(STRAP_NAME, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent, obj.parent_type = coat.parent, coat.parent_type
    obj.matrix_parent_inverse = coat.matrix_parent_inverse.copy()
    obj.matrix_basis = coat.matrix_basis.copy()
    # skinned as the coat under it: each vertex the nearest coat or body vertex's weights; near the case, the pelvis
    groups = {}
    case_ends = [W @ case_point(STRAP_PATH[0][1]), W @ case_point(STRAP_PATH[-1][1])]
    for v in me.vertices:
        world = coat.matrix_world @ v.co
        if min((world - e).length for e in case_ends) < 0.09:
            weights = {"pelvis": 1.0}
        else:
            _co, i, _d = kd.find(Winv @ world)
            o, vi = src[i]
            names = {g.index: g.name for g in o.vertex_groups}
            weights = {names[g.group]: g.weight for g in o.data.vertices[vi].groups if g.weight > 1e-4}
        for name, wgt in weights.items():
            if name not in groups:
                groups[name] = obj.vertex_groups.new(name=name)
            groups[name].add([v.index], wgt, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    return obj


def install():
    """The hip quiver on the open Sentinel_Actions.blend (after sentinel_gear.dress's quiver). Returns what changed."""
    obj = bpy.data.objects.get(QUIVER)
    rig = bpy.data.objects.get("Shared_Humanoid_CC0_Rig")
    if obj is None or rig is None or _STATE:
        return []
    _STATE["basis"] = obj.matrix_basis.copy()
    _STATE["mesh"] = obj.data.name                     # (look 1's quiver, put back by uninstall)
    sg.rb.use_mesh(obj, slim_mesh(obj))
    # placed in the rest pose, then everything put back as found
    scene = bpy.context.scene
    action = rig.animation_data.action if rig.animation_data else None
    frame = scene.frame_current
    pose = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    if rig.animation_data:
        rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    obj.matrix_world = rig.matrix_world @ case_frame()
    _STATE["strap"] = strap(rig).name
    if rig.animation_data:
        rig.animation_data.action = action
    for name, m in pose.items():
        rig.pose.bones[name].matrix_basis = m
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    return [QUIVER, _STATE["strap"]]


def uninstall():
    obj = bpy.data.objects.get(QUIVER)
    if obj is not None and "basis" in _STATE:
        obj.matrix_basis = _STATE["basis"]
        slim, look1 = obj.data, bpy.data.meshes.get(_STATE["mesh"])
        if look1 is not None and slim is not look1:
            obj.data = look1
            bpy.data.meshes.remove(slim)
    strap_obj = bpy.data.objects.get(_STATE.get("strap", ""))
    if strap_obj is not None:
        me = strap_obj.data
        bpy.data.objects.remove(strap_obj, do_unlink=True)
        bpy.data.meshes.remove(me)
    mat = bpy.data.materials.get(STRAP_NAME)
    if mat is not None and mat.users == 0:
        bpy.data.materials.remove(mat)
    _STATE.clear()
