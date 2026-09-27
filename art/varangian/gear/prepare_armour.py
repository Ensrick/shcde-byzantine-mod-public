"""The Varangian's armour: nordwar's "Viking lamellar armor" (Sketchfab, CC BY 4.0; gear/NOTES.md) prepared as his
whole outfit, skinned to his rig, into the git-ignored gear/_source/prepared/varangian_armour.blend and its sidecar
varangian_armour.json.

The download is a static A-pose at 1/90 scale facing +Y: three meshes (Helmet, Torso, Gauntlets_Boots) with their
albedo, metallic, roughness and normal maps. Run on art/varangian/Varangian_Core.blend (only read; never saved):
  1. The armour is scaled x90, turned to face -Y and set on his ground.
  2. Its joints (JOINTS_L, mirrored for the right; the spine, neck and head by height, HEIGHTS) give each of his
     bones a target frame: each bone turns onto the armour's limb and stretches along its own length only (the
     head bone scales evenly, so the helmet keeps its shape). M_b maps the bone from his rest pose to the armour's.
  3. His body (rest pose) is skinned by those M_b into the armour's A-pose. Each armour vertex takes the weights of
     the nearest point of that posed body within its own limb (LIMBS: the limb of the nearest posed bone, so a
     vambrace hanging by the hip takes no weight from the hip), his hands left out; any hand or finger weight
     goes to the forearm. The weights are smoothed along the armour, and small pieces (plates, rivets, buckles)
     take their mean so they stay rigid.
  4. Each vertex goes back to his rest pose through the inverse of its blended matrix (inverse skinning), so the
     armour follows every animation with his Armature modifier.
  5. The gloves are left out (every Gauntlets_Boots piece centred past the wrist, along the forearm): their fingers
     are rigid and open, so they cannot take the B3 power grip. His own hands are shown instead, in the gloves'
     leather (gear/armour.py).
  6. The helmet is seated on his own head (helmet_fit), which stays visible inside it: turned as his head is turned,
     its spectacle guard's eye holes centred on his eyes, and scaled and moved (HELMET_SEARCH) until nothing of his
     head, eyes or brows comes through the bowl, band or guard. The bowl, band and guard move rigidly with his head;
     the mail veil hangs from them, blending down to the fit of the torso at its lower edge.
Materials use the armour's own maps at MAP_PX: its metal (from its metallic map) is steel at the night's standard:
the helmet METAL["Helmet"], the lamellar and splints METAL["Torso"] and METAL["BG"].

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend \
       -Script art/varangian/gear/prepare_armour.py -Tag prepare_armour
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

GEAR = Path(__file__).resolve().parent
SRC = GEAR / "_source" / "nordwar_armour"
MODEL = SRC / "source" / "model" / "model.blend"          # import_dae.py's import of model/model.dae
OUT = GEAR / "_source" / "prepared"
KEY = "varangian_armour"
SOURCE = {"title": "Viking lamellar armor", "author": "nordwar", "profile": "https://sketchfab.com/nordwar",
          "file": "viking-lamellar-armor.zip (source/model.zip: model/model.dae; textures/)", "licence": "CC BY 4.0",
          "url": "https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4"}
RIG = "Shared_Humanoid_CC0_Rig"
BODY = ("Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs", "Male_Peasant_Feet", "CC0_Head_Only")
SCALE = 90.0
GROUND = -0.004                                              # his soles at rest
# The armour's joints, left side (x toward his left, y behind him, z above its soles), from its pieces' axes: the
# upper sleeve, the forearm sleeve and vambrace, the glove, the trouser leg, the boot and its sole (NOTES).
JOINTS_L = {"shoulder": (0.190, 0.030, 1.400), "elbow": (0.290, 0.070, 1.190), "wrist": (0.370, -0.045, 0.990),
            "hip": (0.085, -0.010, 0.880), "knee": (0.134, 0.042, 0.490), "ankle": (0.157, 0.040, 0.085),
            "ball": (0.200, -0.049, 0.020), "toe": (0.222, -0.130, 0.020)}
GLOVE_DIR = (0.057, -0.280, -0.958)                          # the glove's axis, wrist to fingertips
# his central heights at rest (hips, shoulders, neck base, head top) and the armour's (above its soles)
HEIGHTS = ((0.0, 0.0), (0.878, 0.880), (1.304, 1.400), (1.375, 1.460), (1.637, 1.750))
CENTRAL = ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head")
HAND_BONES = ("hand_", "index_", "middle_", "ring_", "pinky_", "thumb_")
# the body's limbs: an armour vertex takes weights only from the limb of its nearest posed bone
LIMBS = {"head": ("Head", "neck_01"), "torso": ("root", "pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l",
                                                "clavicle_r"),
         "arm_l": ("upperarm_l", "lowerarm_l"), "arm_r": ("upperarm_r", "lowerarm_r"),
         "leg_l": ("thigh_l", "calf_l", "foot_l", "ball_l"), "leg_r": ("thigh_r", "calf_r", "foot_r", "ball_r")}
RIGID_SPAN = 0.15                                            # loose pieces smaller than this (m, box diagonal) move rigidly
# Torso pieces centred nearer the middle than this (m) take no arm weight: the cuirass, belt, collar and baldric stay
# on the body when he raises an arm (the sleeves and pauldrons, further out, follow it)
BODY_ONLY_X = 0.17
ARM_BONES = ("upperarm_", "lowerarm_")
SMOOTH = (12, 0.5)                                           # weight smoothing: iterations, share
MAP_PX = 1024
# The helmet (armour frame, world z): its spectacle guard's eye-hole centres (from the guard's inner boundary loops),
# the mail veil's pieces (the two big mail pieces: more vertices than this), and the heights the veil blends between
# (rigid with the head above VEIL[0], the torso's fit at its lower edge VEIL[1])
EYE_HOLES = ((-0.035, -0.127, 1.619), (0.035, -0.127, 1.619))
MAIL_MIN = 150
VEIL = (1.620, 1.453)
HEAD_PARTS = ("CC0_Head_Only", "CC0_Eyes", "CC0_Eyebrows")
# the helmet's seat, searched: even scale around the eyes' spacing; the guard's plane in front of his eye centres (m);
# its height against his eyes (m)
HELMET_SEARCH = {"scale": np.arange(0.90, 1.121, 0.01), "forward": np.arange(0.020, 0.0551, 0.005),
                 "up": np.arange(-0.010, 0.0101, 0.005)}
# (metallic where its metallic map is full, roughness there); elsewhere its own roughness map
METAL = {"Helmet": (0.9, 0.3), "Torso": (0.6, 0.45), "BG": (0.6, 0.45)}
NAMES = {"Helmet": "Helmet", "Torso": "Torso", "Gauntlets_Boots": "BG"}


def mirror(p, side):
    return Vector((p[0] if side == "l" else -p[0], p[1], p[2]))


def central(p):
    """A central rest point (his spine, neck and head) moved to the armour's height."""
    z = float(np.interp(p.z - GROUND, [h[0] for h in HEIGHTS], [h[1] for h in HEIGHTS])) + GROUND
    return Vector((p.x, p.y, z))


def targets(rig):
    """Each bone's (head, tail) in the armour's A-pose (world = his armature space, the rig stands at the origin)."""
    bones = rig.data.bones
    t = {}
    for name in CENTRAL:
        b = bones[name]
        t[name] = (central(b.head_local), central(b.tail_local))
    for s in "lr":
        J = {k: mirror(v, s) + Vector((0, 0, GROUND)) for k, v in JOINTS_L.items()}
        glove = mirror(GLOVE_DIR, s).normalized()
        t[f"clavicle_{s}"] = (central(bones[f"clavicle_{s}"].head_local), J["shoulder"])
        t[f"upperarm_{s}"] = (J["shoulder"], J["elbow"])
        t[f"lowerarm_{s}"] = (J["elbow"], J["wrist"])
        t[f"hand_{s}"] = (J["wrist"], J["wrist"] + glove * bones[f"hand_{s}"].length)
        t[f"thigh_{s}"] = (J["hip"], J["knee"])
        t[f"calf_{s}"] = (J["knee"], J["ankle"])
        t[f"foot_{s}"] = (J["ankle"], J["ball"])
        t[f"ball_{s}"] = (J["ball"], J["toe"])
    return t


def bone_maps(rig, tg):
    """M_b (4x4, armature space) for every bone: its rest frame onto the armour's (turned, stretched along the bone;
    the head evenly); a bone without a target moves with its parent."""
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
        scale = Matrix.Diagonal((s, s, s, 1.0)) if b.name == "Head" else Matrix.Diagonal((1.0, s, 1.0, 1.0))
        M[b.name] = Matrix.Translation(head) @ rot @ scale @ R.inverted()
    return M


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
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        m = inv @ np.array(ev.matrix_world)
        pts.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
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
    """Linear blend skinning of points (n, 3) by weights (n, B) and matrices (B, 4, 4)."""
    A = np.einsum("nb,bij->nij", w, mats)
    return np.einsum("nij,nj->ni", A[:, :3, :3], points) + A[:, :3, 3]


def unskin(points, w, mats):
    """The inverse: each point through the inverse of its blended matrix."""
    A = np.einsum("nb,bij->nij", w, mats)
    Ainv = np.linalg.inv(A)
    return np.einsum("nij,nj->ni", Ainv[:, :3, :3], points) + Ainv[:, :3, 3]


def load_armour():
    """The armour's three meshes from import_dae.py's .blend, x90, facing -Y, on his ground (world = armature)."""
    with bpy.data.libraries.load(str(MODEL), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in NAMES]
    turn = Matrix.Translation((0, 0, 0.9 + GROUND)) @ Matrix.Rotation(np.pi, 4, "Z") @ Matrix.Scale(SCALE, 4)
    out = {}
    for obj in dst.objects:
        me = obj.data.copy()
        me.name = f"Varangian_Armour_{NAMES[obj.name]}_Mesh"
        me.transform(turn @ obj.matrix_basis)
        me.materials.clear()
        out[NAMES[obj.name]] = me
        bpy.data.objects.remove(obj)
    return out


def mesh_co(me):
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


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
    return groups


def segment_distance(points, heads, tails):
    """Distance of every point (n, 3) to every segment (m): (n, m)."""
    d = tails - heads
    t = np.clip(np.einsum("nmk,mk->nm", points[:, None, :] - heads[None], d) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    near = heads[None] + t[..., None] * d[None]
    return np.linalg.norm(points[:, None, :] - near, axis=2)


def transfer(points, body_posed, body_tris, body_w, names, tg, inv):
    """Each point's weights: the nearest point of the posed body within the limb of its nearest posed bone
    (LIMBS), that triangle's weights by barycentric share."""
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
    for s in "lr":                                            # hands and fingers onto the forearm
        hand = [ix[n] for n in names if n.startswith(HAND_BONES) and n.endswith(f"_{s}")]
        w[:, ix[f"lowerarm_{s}"]] += w[:, hand].sum(1)
        w[:, hand] = 0.0
    return w


def smooth(me, w, parts, pts):
    """Weights smoothed along the mesh's edges (SMOOTH), then each small piece takes its mean (rigid)."""
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    deg = np.bincount(e.ravel(), minlength=len(w)).astype(float)
    for _ in range(SMOOTH[0]):
        acc = np.zeros_like(w)
        np.add.at(acc, e[:, 0], w[e[:, 1]])
        np.add.at(acc, e[:, 1], w[e[:, 0]])
        mean = np.where(deg[:, None] > 0, acc / np.maximum(deg[:, None], 1), w)
        w = (1 - SMOOTH[1]) * w + SMOOTH[1] * mean
    for p in parts:
        if np.linalg.norm(pts[p].max(0) - pts[p].min(0)) < RIGID_SPAN:
            w[p] = w[p].mean(0)
    top = np.argsort(-w, axis=1)[:, 4:]                       # at most four bones per vertex
    np.put_along_axis(w, top, 0.0, axis=1)
    w[w < 0.01] = 0.0
    return w / np.maximum(w.sum(1, keepdims=True), 1e-9)


def head_points(rig):
    """His head, eyes and brows at rest (armature space), and his two eye centres."""
    inv = np.array(rig.matrix_world.inverted())
    out = {}
    for name in HEAD_PARTS:
        obj = bpy.data.objects[name]
        co = mesh_co(obj.data)
        m = inv @ np.array(obj.matrix_world)
        out[name] = co @ m[:3, :3].T + m[:3, 3]
    eyes = out["CC0_Eyes"]
    mid = eyes[:, 0].mean()
    return out, eyes[eyes[:, 0] > mid].mean(0), eyes[eyes[:, 0] <= mid].mean(0)


def helmet_fit(rig, me, pts, parts, w, mats, names):
    """The helmet seated on his head (step 6). pts: its vertices in the armour frame (world). Returns their rest
    places (armature space), their weights and the fit."""
    inv = np.array(rig.matrix_world.inverted())
    pa = pts @ inv[:3, :3].T + inv[:3, 3]                                  # armature space
    heads, eye_l, eye_r = head_points(rig)
    eyes = (eye_l + eye_r) / 2
    zax = rig.data.bones["Head"].matrix_local.to_3x3().col[2]              # his face's direction at rest
    fwd = np.array([zax.x, zax.y, 0.0])
    fwd /= np.linalg.norm(fwd)
    yaw = math.atan2(fwd[0], -fwd[1])
    turn = np.array(Matrix.Rotation(yaw, 3, "Z"))
    up = np.array([0.0, 0.0, 1.0])
    holes = np.array(EYE_HOLES).mean(0) @ inv[:3, :3].T + inv[:3, 3]
    mail = [p for p in parts if len(p) > MAIL_MIN]
    rigid = np.concatenate([p for p in parts if len(p) <= MAIL_MIN])
    keep = np.zeros(len(pts), dtype=bool)
    keep[rigid] = True
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", tri)
    tri = tri.reshape(-1, 3)
    tri = tri[keep[tri].all(1)]
    local = pa - holes                                                     # around the eye holes' midpoint
    tree = BVHTree.FromPolygons(local.tolist(), tri.tolist(), all_triangles=True)
    probe = np.vstack(list(heads.values()))
    centre = heads["CC0_Head_Only"][heads["CC0_Head_Only"][:, 2] > eyes[2]].mean(0)

    def pokes(s, d, h):
        """His head's points that come out through the bowl, band or guard (rays from his skull's centre)."""
        anchor = eyes + fwd * d + up * h
        q = ((probe - anchor) @ turn) / s                                  # into the helmet's own frame
        c = ((centre - anchor) @ turn) / s
        n = 0
        for p in q:
            ray = p - c
            dist = np.linalg.norm(ray)
            hit = tree.ray_cast(Vector(c), Vector(ray / dist), dist)
            if hit[0] is not None and hit[3] < dist - 0.001 / s:
                n += 1
        return n

    s_eye = np.linalg.norm(eye_l - eye_r) / abs(EYE_HOLES[1][0] - EYE_HOLES[0][0])
    trials = []
    for s in HELMET_SEARCH["scale"]:
        for d in HELMET_SEARCH["forward"]:
            for h in HELMET_SEARCH["up"]:
                trials.append((pokes(s, d, h), abs(s - s_eye), abs(d - 0.033), abs(h), float(s), float(d), float(h)))
    trials.sort()
    n, _ds, _dd, _dh, s, d, h = trials[0]
    anchor = eyes + fwd * d + up * h
    seat = anchor + (local * s) @ turn.T                                   # the rigid helmet, seated
    rest = unskin(pts, w, mats)                                            # the torso's fit, for the veil's edge
    t = np.clip((VEIL[0] - pts[:, 2]) / (VEIL[0] - VEIL[1]), 0.0, 1.0)
    t[rigid] = 0.0
    rest = (1 - t)[:, None] * seat + t[:, None] * rest
    head = np.zeros(w.shape[1])
    head[names.index("Head")] = 1.0
    w = (1 - t)[:, None] * head + t[:, None] * w
    fit = {"eye_centres": [np.round(eye_l, 4).tolist(), np.round(eye_r, 4).tolist()],
           "face_yaw_deg": round(math.degrees(yaw), 2), "scale": round(s, 3), "scale_by_eye_spacing": round(s_eye, 3),
           "guard_forward_m": round(d, 4), "up_m": round(h, 4), "head_points_through": n,
           "mail_pieces": len(mail), "rigid_vertices": int(len(rigid))}
    return rest, w / np.maximum(w.sum(1, keepdims=True), 1e-9), fit


def packed(path, px, name, colour):
    img = bpy.data.images.load(str(path))
    img.colorspace_settings.name = colour
    img.scale(px, px)
    OUT.mkdir(parents=True, exist_ok=True)
    img.filepath_raw, img.file_format = str(OUT / f"{name}.png"), "PNG"
    img.save()
    bpy.data.images.remove(img)
    tex = bpy.data.images.load(str(OUT / f"{name}.png"))
    tex.name = name
    tex.colorspace_settings.name = colour
    tex.pack()
    tex["gear_model"] = KEY
    return tex


def material(part):
    """The piece's own maps: albedo; metallic scaled to METAL[part][0]; roughness METAL[part][1] where it is metal,
    its own elsewhere; normal."""
    metal, rough = METAL[part]
    name = f"varangian_armour_{part.lower()}"
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    maps = {}
    for kind, colour in (("albedo", "sRGB"), ("metallic", "Non-Color"), ("roughness", "Non-Color"), ("normal", "Non-Color")):
        path = next(SRC.glob(f"textures/{part}_{kind}.*"))
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = packed(path, MAP_PX, f"{name}_{kind}_{MAP_PX}", colour)
        maps[kind] = node
    nt.links.new(maps["albedo"].outputs["Color"], bsdf.inputs["Base Color"])
    scale = nt.nodes.new("ShaderNodeMath")
    scale.operation, scale.inputs[1].default_value = "MULTIPLY", metal
    nt.links.new(maps["metallic"].outputs["Color"], scale.inputs[0])
    nt.links.new(scale.outputs["Value"], bsdf.inputs["Metallic"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    nt.links.new(maps["metallic"].outputs["Color"], mix.inputs["Factor"])
    nt.links.new(maps["roughness"].outputs["Color"], mix.inputs["A"])
    mix.inputs["B"].default_value = rough
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Roughness"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(maps["normal"].outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    nt.nodes.active = maps["albedo"]                          # Workbench's texture colour
    px = np.empty(MAP_PX * MAP_PX * 4, dtype=np.float32)
    maps["albedo"].image.pixels.foreach_get(px)
    mean = px.reshape(-1, 4)[:, :3].mean(0)
    mp = np.empty(MAP_PX * MAP_PX * 4, dtype=np.float32)
    maps["metallic"].image.pixels.foreach_get(mp)
    metal_share = float(mp.reshape(-1, 4)[:, 0].mean())
    mat.diffuse_color = (*[float(v) ** 2.2 for v in mean], 1.0)
    mat.metallic, mat.roughness = metal * metal_share, rough
    mat["gear_model"] = KEY
    return mat, {"mean_albedo_srgb": [round(float(v), 3) for v in mean], "metal_share": round(metal_share, 3)}


def main():
    rig = bpy.data.objects[RIG]
    tg = targets(rig)
    M = bone_maps(rig, tg)
    names = [b.name for b in rig.data.bones]
    mats = np.array([np.array(M[n]) for n in names])
    body_rest, body_tris, body_w = rest_body(rig, BODY)
    body_posed = skin(body_rest, body_w, mats)
    hand = [i for i, n in enumerate(names) if n.startswith(HAND_BONES)]
    on_hand = body_w[:, hand].sum(1) >= 0.5
    body_tris = body_tris[~on_hand[body_tris].any(axis=1)]            # his hands left out of the transfer
    wrists = {s: (Vector(JOINTS_L["wrist"]) * Vector((1 if s == "l" else -1, 1, 1)) + Vector((0, 0, GROUND)),
                  (Vector(JOINTS_L["wrist"]) - Vector(JOINTS_L["elbow"])) * Vector((1 if s == "l" else -1, 1, 1)))
              for s in "lr"}
    armour = load_armour()
    report = {"key": KEY, "source": SOURCE, "scale": SCALE, "joints_left": JOINTS_L, "heights": HEIGHTS,
              "bone_stretch": {n: round((tg[n][1] - tg[n][0]).length / rig.data.bones[n].length, 3) for n in tg},
              "pieces": {}}
    objs = []
    for part, me in armour.items():
        parts = loose_parts(me)
        pts = mesh_co(me)
        w = transfer(pts, body_posed, body_tris, body_w, names, tg, rig.matrix_world.inverted())
        if part == "Torso":                                    # the body's own pieces take no arm weight
            arm = [i for i, n in enumerate(names) if n.startswith(ARM_BONES)]
            spine = names.index("spine_03")
            for p in parts:
                if abs(pts[p][:, 0].mean()) < BODY_ONLY_X:
                    w[np.ix_(p, arm)] = 0.0
                    empty = p[w[p].sum(1) < 1e-6]
                    w[empty, spine] = 1.0
            w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        w = smooth(me, w, parts, pts)
        info = {"vertices_in": len(pts), "faces_in": len(me.polygons), "loose_pieces": len(parts)}
        if part == "BG":                                       # the gloves: pieces centred past a wrist
            gloves = []
            for p in parts:
                c = Vector(pts[p].mean(0).tolist())
                for wrist, fore in wrists.values():
                    if (c - wrist).length < 0.3 and (c - wrist).dot(fore.normalized()) > 0.0:
                        gloves.append(p)
                        break
            drop = np.concatenate(gloves) if gloves else np.array([], dtype=np.int64)
            info["gloves_left_out"] = {"pieces": len(gloves), "vertices": int(len(drop))}
        else:
            drop = np.array([], dtype=np.int64)
        if part == "Helmet":                                   # seated on his own head (step 6)
            rest, w, info["fit"] = helmet_fit(rig, me, pts, parts, w, mats, names)
            print(f"## helmet fit {info['fit']}", flush=True)
        else:
            rest = unskin(pts, w, mats)
        me.vertices.foreach_set("co", rest.reshape(-1))
        me.update()
        obj = bpy.data.objects.new(f"Varangian_Armour_{part}", me)
        for b in np.nonzero(w.sum(0) > 0)[0]:
            g = obj.vertex_groups.new(name=names[b])
            for v in np.nonzero(w[:, b])[0]:
                g.add([int(v)], float(w[v, b]), "REPLACE")
        if len(drop):
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.verts[i] for i in drop], context="VERTS")
            bm.to_mesh(me)
            bm.free()
        mat, look = material(part)
        me.materials.append(mat)
        me["gear_model"] = KEY
        me["gear_source"] = f"{SOURCE['title']} by {SOURCE['author']}, {SOURCE['url']}"
        me["gear_title"], me["gear_author"], me["gear_licence"] = SOURCE["title"], SOURCE["author"], SOURCE["licence"]
        obj["gear_model"] = KEY
        info.update({"vertices": len(me.vertices), "faces": len(me.polygons), "look": look,
                     "bones": sorted({names[b] for b in np.nonzero(w.sum(0) > 0)[0]})})
        if part != "Helmet":                                   # the helmet has its own seat, not the round trip
            info["round_trip_error_mm"] = round(float(np.abs(skin(rest, w, mats) - pts).max()) * 1000, 3)
        report["pieces"][part] = info
        objs.append(obj)
        print(f"## {part}: {info}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{KEY}.blend"
    bpy.data.libraries.write(str(path), set(objs), fake_user=True, compress=True)
    (OUT / f"{KEY}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)


main()
