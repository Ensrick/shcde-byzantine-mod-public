"""The Border Rider's warrior outfit: den4ikk669's "Warrior medieval knight holding shield and sword" (CGTrader, Royalty
Free License, No AI; NOTES.md) prepared as the rider's whole outfit, skinned to the shared rig, into the git-ignored
_source/prepared/warrior.blend and its sidecar warrior.json. The fit is varangian-gear's (art/varangian/gear/
prepare_armour.py, only read): the model's joints give bone targets, the rider's body is posed into the model's
stance, each model vertex takes the weights of the nearest posed body point within its own limb, and every vertex
goes back to the rider's rest pose through the inverse of its blended matrix.

The download is one mesh of 38 loose pieces in decimetres, 1.885 m tall, facing -Y, in a static A-pose; the preview's
spear and shield are not in it. Run on the uniform-scale base (only read; never saved):
  pwsh -File art/horse/blender.ps1 art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend art/border_rider_warrior/prepare_warrior.py prepare_warrior

1. Imported at 0.1 (decimetres to metres); its pieces named by size (PIECES, checked against their sizes).
2. Its joints (JOINTS_L, mirrored for the right; the spine by height, HEIGHTS) give each bone a target: it turns onto
   the model's limb and stretches along its own length. The head moves without turning or scaling, so its eyes sit
   on the model's eyes: the model's own head, face, beard and hood are the rider's (his own head is hidden).
3. The weights: the rider's body in the model's stance; each vertex takes the nearest posed body point's weights
   within the limb of its nearest posed bone (hands left out: their weight goes to the forearm); smoothed along the
   mesh; pieces smaller than RIGID_SPAN move rigidly.
4. The skirt, for riding: the mail and the tunic are split front and back below the saddle's fork (SPLIT), each
   half on its own thigh only, the thigh's share falling toward the hem to SKIRT_THIGH (the rest to the pelvis) so
   it hangs rather than following the thigh forward. The split opens into a riding slit (SLIT): each half's middle
   drawn toward its own side, the tunic's gap wider than the mail's. Its vertices carry "Warrior_Skirt" (0 at the
   belt, 1 at the hem): the share warrior.py moves when it drapes the skirt over the saddle, the horse and the ground
   each frame.
5. The model's open hands are left out: the rider's own hands take the grips.
Materials: flat colours sampled from the preview (COLOURS; the textures are not yet downloaded), the tunic neutral and
marked team colour (TEAM). The metal is at the night's standard: polished steel on the helmet, the coat standard on the
mail, Cycles' base at half its brightness.
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
SRC = HERE / "_source" / "den4ikk669_warrior"
OBJ = SRC / "Warrior.obj"
OUT = HERE / "_source" / "prepared"
KEY = "den4ikk669_warrior"
SOURCE = {"title": "Warrior medieval knight holding shield and sword", "author": "den4ikk669",
          "licence": "CGTrader Royalty Free License (No AI)", "item": 3724786,
          "url": "https://www.cgtrader.com/free-3d-models/character/fantasy-character/warrior-47fafdce-d6b2-40c2-8349-c961ccb165ce",
          "file": "Warrior.obj (2,200,998 bytes, SHA-256 e1c8af813980d03032c7629e0e3e3c3c0676e830bde50cd00b0a6842db8ebc55)"}
RIG = "Shared_Humanoid_CC0_Rig"
BODY = ("Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs", "Male_Peasant_Feet", "CC0_Head_Only")
SCALE = 0.1
# The pieces by size (largest first, as loose parts): their roles; the rest are the leather strips on the upper arms
PIECES = {0: "tunic", 1: "head", 2: "mail", 3: "hand", 4: "hand", 5: "eye", 6: "eye", 7: "helmet", 8: "trousers",
          9: "belt", 10: "harness", 11: "boot", 12: "boot", 13: "hood", 14: "shoulder", 15: "shoulder", 16: "buckle",
          17: "bracer", 18: "bracer", 31: "beard", 34: "beard", 37: "buckle"}
SIZES = (1207, 1030, 896, 419, 419, 382, 382, 341, 340, 292, 292, 221, 221, 214)
ROLES = ("tunic", "head", "mail", "eye", "helmet", "trousers", "belt", "harness", "boot", "wraps", "hood", "shoulder",
         "buckle", "bracer", "beard", "strips")
# The model's joints, left side (x toward his left, y behind him, z above its soles), from its pieces' axes (NOTES):
# the sleeve, the bracer and the hand, the trouser leg and the boot
JOINTS_L = {"shoulder": (0.200, 0.020, 1.430), "elbow": (0.295, -0.070, 1.200), "wrist": (0.302, -0.280, 1.118),
            "hip": (0.100, 0.050, 0.940), "knee": (0.140, 0.080, 0.520), "ankle": (0.150, 0.100, 0.090),
            "ball": (0.155, -0.035, 0.020), "toe": (0.155, -0.090, 0.020)}
HAND_DIR = (-0.23, -0.89, -0.39)                             # the model's hand, wrist to fingertips
# the rider's central heights at rest (hips, shoulders, neck base) and the model's (above its soles)
HEIGHTS = ((0.0, 0.0), (0.874, 0.940), (1.299, 1.430), (1.372, 1.500))
EYES = (0.0, -0.074, 1.700)                                  # the model's eyes' midpoint
CENTRAL = ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01")
HAND_BONES = ("hand_", "index_", "middle_", "ring_", "pinky_", "thumb_")
LIMBS = {"head": ("Head", "neck_01"), "torso": ("root", "pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l",
                                                "clavicle_r"),
         "arm_l": ("upperarm_l", "lowerarm_l"), "arm_r": ("upperarm_r", "lowerarm_r"),
         "leg_l": ("thigh_l", "calf_l", "foot_l", "ball_l"), "leg_r": ("thigh_r", "calf_r", "foot_r", "ball_r")}
RIGID_SPAN = 0.15                                            # pieces smaller than this (m, box diagonal) move rigidly
# torso pieces centred nearer the middle than this (m) take no arm weight (the mail, belt and harness stay on the body
# when he raises an arm; the sleeves and strips, further out, follow it)
BODY_ONLY_X = 0.17
SMOOTH = (12, 0.5)                                           # weight smoothing: iterations, share
# the skirt, the model's frame: split front and back below `top` (the faces across the middle), for the mail and the
# tunic: from the belt, so when he sits the parting runs from his lap over the saddle's fork (it began at the crotch,
# 0.88, until the author asked for the parting; from 1.0 the pommel hid it); it runs from the belt to the hem; the
# thigh's share at the hem
SPLIT = {"top": 1.06, "roles": ("mail", "tunic")}
SEAM_X = 1e-4                                                # m: the seam lies on the middle (x = 0)
SKIRT = {"belt": 1.06, "hem": 0.58, "roles": ("mail", "tunic")}
SKIRT_THIGH = 0.45
# the riding slit (the author, 2026-09-27: "a parting down the middle of his armor ... and a gap in the skirt"): below
# the split's top each half's middle is drawn toward its own side, so the split opens front and back, the mail and the
# tunic under it alike (a wider gap in the tunic pushed it through the mail): half the gap (m); fully open this far
# below the top; fading out this far from the middle
SLIT = {"half": {"mail": 0.11, "tunic": 0.11}, "ramp": 0.06, "fall": 0.24}
# the tunic's middle under the mail's torso (|x| below this, z between these): never seen, and in the mounted poses it
# pushed through the mail's chest and belly (patches of team colour on the mail); left out
TUNIC_UNDER_MAIL = {"x": 0.20, "z": (1.10, 1.48)}
WRAPS_ABOVE = 0.14                                           # the boot piece: leg wraps above this height (m), boot below
# (sRGB colour, metallic, roughness, Cycles tone) per role, sampled from the preview (NOTES); the tunic (its skirt, hem
# and sleeves) is team colour (the author, 2026-09-27: "Yes to the tunic and sleeves having team color"): neutral,
# albedo 0.67, its material marked team_colour; the beard and moustache black ("can we make his beard black instead of
# blonde"), a little lifted and glossy so they read as hair
TEAM = ("tunic",)
COLOURS = {"tunic": ((214, 214, 214), 0.0, 0.8, 1.0), "head": ((195, 151, 140), 0.0, 0.6, 1.0),
           "mail": ((150, 154, 162), 0.6, 0.45, 0.5), "eye": ((88, 96, 104), 0.0, 0.4, 1.0),
           "helmet": ((160, 170, 178), 0.9, 0.3, 0.5), "trousers": ((89, 86, 58), 0.0, 0.8, 1.0),
           "belt": ((84, 78, 82), 0.0, 0.6, 1.0), "harness": ((134, 92, 85), 0.0, 0.6, 1.0),
           "boot": ((70, 52, 47), 0.0, 0.6, 1.0), "wraps": ((130, 118, 108), 0.0, 0.9, 1.0),
           "hood": ((109, 77, 66), 0.0, 0.8, 1.0), "shoulder": ((124, 85, 75), 0.0, 0.6, 1.0),
           "buckle": ((150, 150, 155), 0.9, 0.3, 0.5), "bracer": ((76, 69, 70), 0.0, 0.6, 1.0),
           "beard": ((48, 42, 38), 0.0, 0.55, 1.0), "strips": ((124, 85, 75), 0.0, 0.6, 1.0)}


def linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def mirror(p, side):
    return Vector((p[0] if side == "l" else -p[0], p[1], p[2]))


def central(p):
    """A central rest point (his spine and neck) moved to the model's height."""
    z = float(np.interp(p.z, [h[0] for h in HEIGHTS], [h[1] for h in HEIGHTS],
                        right=p.z + HEIGHTS[-1][1] - HEIGHTS[-1][0]))
    return Vector((p.x, p.y, z))


def eyes_at_rest(rig):
    inv = np.array(rig.matrix_world.inverted())
    obj = bpy.data.objects["CC0_Eyes"]
    co = mesh_co(obj.data)
    m = inv @ np.array(obj.matrix_world)
    co = co @ m[:3, :3].T + m[:3, 3]
    mid = co[:, 0].mean()
    return 0.5 * (co[co[:, 0] > mid].mean(0) + co[co[:, 0] <= mid].mean(0))


def targets(rig):
    """Each bone's (head, tail) in the model's stance (world = his armature space: the rig stands at the origin)."""
    bones = rig.data.bones
    t = {}
    for name in CENTRAL:
        b = bones[name]
        t[name] = (central(b.head_local), central(b.tail_local))
    shift = Vector(EYES) - Vector(eyes_at_rest(rig).tolist())            # the head: moved, not turned or scaled
    shift.x = 0.0                                                         # (his eye meshes sit 15 mm off his middle)
    t["Head"] = (bones["Head"].head_local + shift, bones["Head"].tail_local + shift)
    t["neck_01"] = (t["neck_01"][0], t["Head"][0])
    for s in "lr":
        J = {k: mirror(v, s) for k, v in JOINTS_L.items()}
        hand = mirror(HAND_DIR, s).normalized()
        t[f"clavicle_{s}"] = (central(bones[f"clavicle_{s}"].head_local), J["shoulder"])
        t[f"upperarm_{s}"] = (J["shoulder"], J["elbow"])
        t[f"lowerarm_{s}"] = (J["elbow"], J["wrist"])
        t[f"hand_{s}"] = (J["wrist"], J["wrist"] + hand * bones[f"hand_{s}"].length)
        t[f"thigh_{s}"] = (J["hip"], J["knee"])
        t[f"calf_{s}"] = (J["knee"], J["ankle"])
        t[f"foot_{s}"] = (J["ankle"], J["ball"])
        t[f"ball_{s}"] = (J["ball"], J["toe"])
    return t, shift


def bone_maps(rig, tg):
    """M_b (4x4, armature space) for every bone: its rest frame onto the model's (turned, stretched along the bone;
    the head only moved); a bone without a target moves with its parent."""
    inv = rig.matrix_world.inverted()
    M = {}
    for b in sorted(rig.data.bones, key=lambda b: len(b.parent_recursive)):     # parents first
        if b.name not in tg:
            M[b.name] = M[b.parent.name] if b.parent else Matrix.Identity(4)
            continue
        head, tail = (inv @ p for p in tg[b.name])
        R = b.matrix_local
        y_rest = (R.to_3x3() @ Vector((0, 1, 0))).normalized()
        y_new = (tail - head).normalized()
        rot = (y_rest.rotation_difference(y_new).to_matrix() @ R.to_3x3()).to_4x4()
        s = (tail - head).length / b.length
        scale = Matrix.Diagonal((1.0, s, 1.0, 1.0)) if b.name != "Head" else Matrix.Identity(4)
        M[b.name] = Matrix.Translation(head) @ rot @ scale @ R.inverted()
    return M


def mesh_co(me):
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def rest_body(rig, names):
    """His body meshes at rest in armature space: points, triangles and bone weights (normalised)."""
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bone_ix = {b.name: i for i, b in enumerate(rig.data.bones)}
    inv = np.array(rig.matrix_world.inverted())
    pts, tris, ws, off = [], [], [], 0
    for name in names:
        obj = bpy.data.objects[name]
        ev = obj.evaluated_get(dg)
        me = ev.to_mesh()
        assert len(me.vertices) == len(obj.data.vertices), name
        co = mesh_co(me)
        m = inv @ np.array(ev.matrix_world)
        pts.append(co @ m[:3, :3].T + m[:3, 3])
        me.calc_loop_triangles()
        t = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
        me.loop_triangles.foreach_get("vertices", t)
        tris.append(t.reshape(-1, 3) + off)
        off += len(me.vertices)
        ev.to_mesh_clear()
        groups = {g.index: bone_ix.get(g.name) for g in obj.vertex_groups}
        w = np.zeros((len(obj.data.vertices), len(bone_ix)))
        for v in obj.data.vertices:
            for g in v.groups:
                b = groups.get(g.group)
                if b is not None:
                    w[v.index, b] += g.weight
        ws.append(w)
    rig.data.pose_position = "POSE"
    w = np.vstack(ws)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    return np.vstack(pts), np.vstack(tris), w


def skin(points, w, mats):
    A = np.einsum("nb,bij->nij", w, mats)
    return np.einsum("nij,nj->ni", A[:, :3, :3], points) + A[:, :3, 3]


def unskin(points, w, mats):
    A = np.einsum("nb,bij->nij", w, mats)
    Ainv = np.linalg.inv(A)
    return np.einsum("nij,nj->ni", Ainv[:, :3, :3], points) + Ainv[:, :3, 3]


def loose_parts(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen, groups = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            x = stack.pop()
            comp.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index)
                    stack.append(y)
        groups.append(np.array(comp))
    bm.free()
    return sorted(groups, key=lambda p: -len(p))


def segment_distance(points, heads, tails):
    d = tails - heads
    t = np.clip(np.einsum("nmk,mk->nm", points[:, None, :] - heads[None], d) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    near = heads[None] + t[..., None] * d[None]
    return np.linalg.norm(points[:, None, :] - near, axis=2)


def transfer(points, body_posed, body_tris, body_w, names, tg, inv):
    """Each point's weights: the nearest point of the posed body within the limb of its nearest posed bone (LIMBS),
    that triangle's weights by barycentric share; hand and finger weight onto the forearm."""
    limb_of = {b: limb for limb, bones in LIMBS.items() for b in bones}
    ix = {n: i for i, n in enumerate(names)}
    dominant = body_w[body_tris].mean(1).argmax(1)
    tri_limb = np.array([limb_of.get(names[b], "torso") for b in dominant])
    trees = {}
    for limb in LIMBS:
        sel = body_tris[tri_limb == limb]
        trees[limb] = (BVHTree.FromPolygons(body_posed.tolist(), sel.tolist(), all_triangles=True), sel)
    seg = [b for b in limb_of if b in tg]
    heads = np.array([list(inv @ tg[b][0]) for b in seg])
    tails = np.array([list(inv @ tg[b][1]) for b in seg])
    nearest = segment_distance(points, heads, tails).argmin(1)
    w = np.zeros((len(points), body_w.shape[1]))
    for i, p in enumerate(points):
        tree, tris = trees[limb_of[seg[nearest[i]]]]
        loc, _n, f, _d = tree.find_nearest(Vector(p))
        a, b, c = body_posed[tris[f]]
        v0, v1, v2 = b - a, c - a, np.array(loc) - a
        d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
        den = d00 * d11 - d01 * d01
        u = (d11 * d20 - d01 * d21) / den if den else 0.0
        v = (d00 * d21 - d01 * d20) / den if den else 0.0
        bary = np.clip(np.array([1 - u - v, u, v]), 0, 1)
        w[i] = bary / bary.sum() @ body_w[tris[f]]
    for s in "lr":
        hand = [ix[n] for n in names if n.startswith(HAND_BONES) and n.endswith(f"_{s}")]
        w[:, ix[f"lowerarm_{s}"]] += w[:, hand].sum(1)
        w[:, hand] = 0.0
    return w


def smooth(edges, w, parts, pts):
    deg = np.bincount(edges.ravel(), minlength=len(w)).astype(float)
    for _ in range(SMOOTH[0]):
        acc = np.zeros_like(w)
        np.add.at(acc, edges[:, 0], w[edges[:, 1]])
        np.add.at(acc, edges[:, 1], w[edges[:, 0]])
        mean = np.where(deg[:, None] > 0, acc / np.maximum(deg[:, None], 1), w)
        w = (1 - SMOOTH[1]) * w + SMOOTH[1] * mean
    for p in parts:
        if np.linalg.norm(pts[p].max(0) - pts[p].min(0)) < RIGID_SPAN:
            w[p] = w[p].mean(0)
    return w


def top4(w):
    top = np.argsort(-w, axis=1)[:, 4:]
    np.put_along_axis(w, top, 0.0, axis=1)
    w[w < 0.01] = 0.0
    return w / np.maximum(w.sum(1, keepdims=True), 1e-9)


def material(role):
    """A flat colour: the node for Cycles (the base at its tone), the viewport values for Workbench."""
    srgb, metallic, rough, tone = COLOURS[role]
    base = linear([v / 255 for v in srgb])
    mat = bpy.data.materials.new(f"Warrior_{role.capitalize()}")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*[v * tone for v in base], 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metallic, rough
    mat.diffuse_color = (*base, 1.0)
    mat.metallic, mat.roughness = metallic, rough
    mat["gear_model"] = KEY
    if role in TEAM:
        mat["team_colour"] = 1.0
    return mat


def main():
    rig = bpy.data.objects[RIG]
    human_tt = bpy.data.objects.get("Shared_Humanoid_Height")
    if human_tt is not None:
        human_tt.location = (0.0, 0.0, 0.0)                        # (as br_common.Scene: armature space = world)
    bpy.context.view_layer.update()
    tg, shift = targets(rig)
    M = bone_maps(rig, tg)
    names = [b.name for b in rig.data.bones]
    mats = np.array([np.array(M[n]) for n in names])
    body_rest, body_tris, body_w = rest_body(rig, BODY)
    body_posed = skin(body_rest, body_w, mats)
    hand = [i for i, n in enumerate(names) if n.startswith(HAND_BONES)]
    on_hand = body_w[:, hand].sum(1) >= 0.5
    body_tris = body_tris[~on_hand[body_tris].any(axis=1)]            # his hands left out of the transfer
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=str(OBJ), global_scale=SCALE)
    src = [o for o in bpy.data.objects if o not in before][0]
    me = src.data.copy()
    me.name = "Warrior_Outfit_Mesh"
    me.transform(src.matrix_world)
    bpy.data.objects.remove(src)
    parts = loose_parts(me)
    assert len(parts) == 38 and tuple(len(p) for p in parts[:len(SIZES)]) == SIZES, [len(p) for p in parts]
    pts = mesh_co(me)
    vrole = np.full(len(pts), "strips", dtype=object)
    for k, p in enumerate(parts):
        vrole[p] = PIECES.get(k, "strips")
    report = {"key": KEY, "source": SOURCE, "scale": SCALE, "joints_left": JOINTS_L, "heights": HEIGHTS,
              "head_shift_m": [round(v, 4) for v in shift],
              "bone_stretch": {n: round((tg[n][1] - tg[n][0]).length / rig.data.bones[n].length, 3) for n in tg}}
    # weights
    w = transfer(pts, body_posed, body_tris, body_w, names, tg, rig.matrix_world.inverted())
    arm = [i for i, n in enumerate(names) if n.startswith(("upperarm_", "lowerarm_"))]
    spine = names.index("spine_03")
    for k, p in enumerate(parts):                                   # the body's own pieces take no arm weight
        if PIECES.get(k, "strips") in ("mail", "belt", "harness", "buckle"):
            w[np.ix_(p, arm)] = 0.0
            empty = p[w[p].sum(1) < 1e-6]
            w[empty, spine] = 1.0
    tun = parts[0]                                                  # the tunic: its middle (not the sleeves) as the mail
    mid = tun[np.abs(pts[tun, 0]) < BODY_ONLY_X]
    w[np.ix_(mid, arm)] = 0.0
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", e)
    edges = e.reshape(-1, 2)
    w = smooth(edges, w, parts, pts)
    # the split, the roles on the faces, the hands left out (bmesh; each new vertex keeps its source's index)
    skirt = np.array([r in SKIRT["roles"] for r in vrole]) & (pts[:, 2] < SKIRT["belt"])
    depth = np.clip((SKIRT["belt"] - pts[:, 2]) / (SKIRT["belt"] - SKIRT["hem"]), 0.0, 1.0) * skirt
    bm = bmesh.new()
    bm.from_mesh(me)
    src_layer = bm.verts.layers.int.new("source")
    for v in bm.verts:
        v[src_layer] = v.index
    role_ix = {r: i for i, r in enumerate(ROLES)}
    layer = bm.faces.layers.int.new("role")
    for f in bm.faces:
        ix = [v.index for v in f.verts]
        r = vrole[ix[0]]
        if r == "boot" and pts[ix, 2].mean() > WRAPS_ABOVE:
            r = "wraps"
        f[layer] = role_ix.get(r, role_ix["strips"])
    low, high = TUNIC_UNDER_MAIL["z"]
    hidden = [f for f in bm.faces if vrole[f.verts[0][src_layer]] == "tunic"
              and abs(f.calc_center_median().x) < TUNIC_UNDER_MAIL["x"] and low < f.calc_center_median().z < high]
    report["tunic_faces_left_out_under_the_mail"] = len(hidden)
    bmesh.ops.delete(bm, geom=hidden, context="FACES")
    # the skirt's faces that cross the middle (two at the mail's front) are cut on it first, so the split runs through;
    # a vertex the cut makes takes its source from its nearest end
    faces = [f for f in bm.faces if vrole[f.verts[0][src_layer]] in SPLIT["roles"] and f.calc_center_median().z < SPLIT["top"]]
    geom = list({g for f in faces for g in (*f.edges, *f.verts)}) + faces
    cut = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0.0, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0), dist=SEAM_X)
    made = [g for g in cut["geom_cut"]
            if isinstance(g, bmesh.types.BMVert) and (g.co - Vector(pts[g[src_layer]].tolist())).length > 1e-6]
    for v in made:
        ends = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) not in made]
        v[src_layer] = min(ends, key=lambda u: (u.co - v.co).length)[src_layer]
    report["skirt_vertices_cut_on_the_middle"] = len(made)
    seam = [e for e in bm.edges if all(vrole[v[src_layer]] in SPLIT["roles"] and abs(v.co.x) < SEAM_X for v in e.verts)
            and 0.5 * (e.verts[0].co.z + e.verts[1].co.z) < SPLIT["top"]]
    report["skirt_seam_edges"] = len(seam)
    bmesh.ops.split_edges(bm, edges=seam)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if vrole[v[src_layer]] == "hand"], context="VERTS")
    bm.verts.ensure_lookup_table()
    source = np.array([v[src_layer] for v in bm.verts])
    co = np.array([v.co[:] for v in bm.verts])                      # (the cut's vertices lie between their sources)
    side = np.sign(co[:, 0])                                        # +1 his left, -1 his right
    for v in bm.verts:                                              # the seam's two copies: the side of their faces
        if abs(v.co.x) < SEAM_X and depth[v[src_layer]] > 0.0 and v.link_faces:
            side[v.index] = np.sign(sum(f.calc_center_median().x for f in v.link_faces)) or 1.0
    bm.to_mesh(me)
    bm.free()
    report["hands_left_out_vertices"] = int(len(pts) - len(set(source.tolist())))
    # the skirt's weights: each half on its own thigh, the thigh's share falling to SKIRT_THIGH at the hem, the calf's
    # to the thigh
    w, pts = w[source], co
    depth = np.clip((SKIRT["belt"] - pts[:, 2]) / (SKIRT["belt"] - SKIRT["hem"]), 0.0, 1.0) * \
        (np.isin(vrole[source], SKIRT["roles"]) & (pts[:, 2] < SKIRT["belt"]))
    # the riding slit (SLIT), opened in the model's stance before the fit's way back to his rest pose
    role_v = vrole[source]
    below = np.clip((SPLIT["top"] - pts[:, 2]) / SLIT["ramp"], 0.0, 1.0)
    for r, half in SLIT["half"].items():
        sel = (role_v == r) & (depth > 0.0) & (below > 0.0)
        fade = np.clip(1.0 - np.abs(pts[sel, 0]) / SLIT["fall"], 0.0, 1.0)
        pts[sel, 0] += side[sel] * half * below[sel] * fade
    report["slit"] = SLIT
    pelvis = names.index("pelvis")
    for s, sign in (("l", 1.0), ("r", -1.0)):
        other = "r" if s == "l" else "l"
        own = (depth > 0.0) & (side == sign)
        for bone in (f"thigh_{other}", f"calf_{other}", f"foot_{other}", f"ball_{other}"):
            b = names.index(bone)
            w[own, pelvis] += w[own, b]
            w[own, b] = 0.0
        for bone in (f"calf_{s}", f"foot_{s}", f"ball_{s}"):
            b = names.index(bone)
            w[own, names.index(f"thigh_{s}")] += w[own, b]
            w[own, b] = 0.0
        th = names.index(f"thigh_{s}")
        k = 1.0 - (1.0 - SKIRT_THIGH) * depth[own]
        moved = w[own, th] * (1.0 - k)
        w[own, th] -= moved
        w[own, pelvis] += moved
    w = top4(w)
    rest = unskin(pts, w, mats)
    report["round_trip_error_mm"] = round(float(np.abs(skin(rest, w, mats) - pts).max()) * 1000, 3)
    me.vertices.foreach_set("co", rest.reshape(-1))
    me.update()
    if me.uv_layers:
        me.uv_layers[0].name = "UVMap"
    obj = bpy.data.objects.new("Warrior_Outfit", me)
    bpy.context.scene.collection.objects.link(obj)
    for b in np.nonzero(w.sum(0) > 0)[0]:
        g = obj.vertex_groups.new(name=names[b])
        for v in np.nonzero(w[:, b])[0]:
            g.add([int(v)], float(w[v, b]), "REPLACE")
    g = obj.vertex_groups.new(name="Warrior_Skirt")
    for v in np.nonzero(depth > 0.0)[0]:
        g.add([int(v)], float(depth[v]), "REPLACE")
    me.materials.clear()
    for r in ROLES:
        me.materials.append(material(r))
    role = np.zeros(len(me.polygons), dtype=int)
    me.attributes["role"].data.foreach_get("value", role)
    me.polygons.foreach_set("material_index", role.tolist())
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    me["gear_model"] = KEY
    me["gear_source"] = f"{SOURCE['title']} by {SOURCE['author']}, {SOURCE['url']} ({SOURCE['licence']})"
    obj["gear_model"] = KEY
    counts = {r: int((role == i).sum()) for i, r in enumerate(ROLES)}
    report.update({"vertices": len(me.vertices), "faces": len(me.polygons), "faces_per_role": counts,
                   "skirt_vertices": int((depth > 0).sum()),
                   "bones": sorted({names[b] for b in np.nonzero(w.sum(0) > 0)[0]})})
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "warrior.blend"
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))
    bpy.data.libraries.write(str(path), {obj}, fake_user=True, compress=True)
    (OUT / "warrior.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)
    for k, v in report.items():
        print(f"## {k}: {json.dumps(v)}")


main()
