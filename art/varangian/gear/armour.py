"""The Varangian's armour at render time: nordwar's "Viking lamellar armor" without its helmet
(gear/prepare_armour.py) worn over his body on his rig, with mayconcorreia67's "Medieval Helmet"
(gear/prepare_helmet.py, HELMET), in place of the outfit's coat, mail, sleeves and helmet. The helmet is a gear
model of its own: wear_armour(helmet=...) takes any prepared helmet's key (or None), and aventail=False leaves its
coif and mail rings off.

He stays inside it: his head, face, eyes and brows under the helmet, his neck at the collar, and his hands and
wrists, which stay in the gloves' leather so the B3 power grip on every haft is unchanged. Where the armour covers
him whole (the torso under the cuirass and gambeson, the arms under the sleeves and vambraces, the legs in the
trousers and boots) his body is hidden, since in motion it would come through. The rest of him shows (shown_mask):
  - his head, face and neck (his head mesh) and his hands (OWN), but where they come out through the armour
    (THROUGH: the armour under them, before their own mesh's far side, and none over them); his eyes and brows always
    (EYES): the helmet's bowl, bands and guard move with his head, and its fit leaves none of their points through
    them;
  - his wrists at the vambraces' ends (GAPS) wherever the game's camera sees them past the armour (VIEWS), but where
    they come through;
  - his throat under his head mesh's neck, where his body mesh's neck opening dips in a notch that the outfit's mail
    liner covered and the collar's opening shows: throat() closes it with his skin (THROAT). His body mesh itself
    stays hidden: at the collar it lies on the collar's own surface.

In memory only (the prepared file's licence forbids passing the model on): strip_armour() takes it all off before
any save, and puts the outfit, his body's materials, vertex groups and modifiers back as they were.

  import armour; armour.wear_armour()      # after the .blend is open, the rig posed or not
"""

import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

PREPARED = Path(__file__).resolve().parent / "_source" / "prepared"
FILE = PREPARED / "varangian_armour.blend"
KEY = "varangian_armour"
HELMET = "varangian_helmet"                    # PREPARED/<key>.blend; its aventail's objects are tagged helmet_part
RIG = "Shared_Humanoid_CC0_Rig"
# the outfit it replaces, hidden while it is worn
HIDDEN = ("Sol_Lamellar_Coat", "Sol_Lamellar_Plates", "Byzantine_Fitted_Helmet", "Byzantine_Mail_Gorget",
          "Byzantine_Mail_Front_Slit_Liner", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R",
          "Shared_Humanoid_Rectangular_Buckle")
# his body: shown wherever the armour does not cover it
BODY = ("Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs", "Male_Peasant_Feet", "CC0_Head_Only",
        "CC0_Eyes", "CC0_Eyebrows")
GLOVED = "Male_Peasant_Arms"                   # his arms mesh: what shows of it (hands, wrists) is in glove leather
GLOVE = {"srgb": (0.25, 0.208, 0.184), "roughness": 0.6}      # the gloves' leather: the BG map's mean colour
# through: the armour within THROUGH["under"] m inward from the vertex, before the far side of its own mesh, and none
# within THROUGH["over"] m out along its outward normal
THROUGH = {"under": 0.08, "over": 0.035}
# his own: per body mesh, None for all of it, else the bones whose weight (at least OWN_WEIGHT of it) makes a vertex
# his hand
OWN = {"CC0_Head_Only": None, "CC0_Eyes": None, "CC0_Eyebrows": None,
       "Male_Peasant_Arms": ("hand_", "index_", "middle_", "ring_", "pinky_", "thumb_")}
OWN_WEIGHT = 0.3
EYES = ("CC0_Eyes", "CC0_Eyebrows")
# the gaps: per body mesh, its vertices within GAPS[mesh][1] m of the rest segments of the bones GAPS[mesh][0]
GAPS = {"Male_Peasant_Arms": (("hand_l", "hand_r"), 0.08)}
# the game's camera looks 30 degrees down (render_sprites.Camera) from every side as he turns; its directions here,
# a little higher and lower too for his motion: elevations (degrees) and the number of sides
VIEWS = {"elevations": (15.0, 30.0, 45.0), "sides": 16}
# his throat: his body mesh's neck opening dips in a notch at the front, below the bottom of his head mesh's neck (the
# outfit's mail liner covered it), and the collar's opening shows it. throat() closes it with his skin: in front of
# his neck (within half_width m of his middle, y below front, between the heights bottom and top, rest pose, m),
# columns from the lowest point of his head mesh's neck to the highest of his body mesh (each within column m of the
# column's x), each point weighted between the two it spans, in his head's skin as at the throat. Each column starts
# tuck m up and back inside his head mesh's neck, so no seam opens between them
THROAT = {"half_width": 0.05, "front": -0.02, "bottom": 1.30, "top": 1.41, "columns": 11, "rows": 4, "column": 0.008,
          "tuck": 0.008}
HEAD_MESH, BODY_MESH = "CC0_Head_Only", "Male_Peasant_Body"
MASK, GROUP = "Varangian_Armour_Shown_Only", "Varangian_Armour_Shown"
_WORN = {}


def _linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def glove_material():
    mat = bpy.data.materials.get("Varangian_Armour_Glove") or bpy.data.materials.new("Varangian_Armour_Glove")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    colour = (*_linear(GLOVE["srgb"]), 1.0)
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = GLOVE["roughness"]
    mat.diffuse_color, mat.roughness = colour, GLOVE["roughness"]
    mat["gear_model"] = KEY
    return mat


def _rest_world(obj):
    """An object's rest shape (its mesh as saved: the armature's rest pose) in world space, with vertex normals."""
    me = obj.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    no = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("normal", no)
    m = np.array(obj.matrix_world)
    n = no.reshape(-1, 3) @ np.linalg.inv(m[:3, :3])                    # normals by the inverse transpose
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3], n


def _tree(objs):
    """One BVH of the objects' rest shapes (world)."""
    pts, tris, off = [], [], 0
    for obj in objs:
        p, _n = _rest_world(obj)
        obj.data.calc_loop_triangles()
        t = np.empty(len(obj.data.loop_triangles) * 3, dtype=np.int64)
        obj.data.loop_triangles.foreach_get("vertices", t)
        pts.append(p)
        tris.append(t.reshape(-1, 3) + off)
        off += len(p)
    return BVHTree.FromPolygons(np.vstack(pts).tolist(), np.vstack(tris).tolist(), all_triangles=True)


def candidates(obj, pts):
    """The body object's vertices that may show: his own (OWN), and the gaps around them (GAPS) that are not his
    own; none of the rest."""
    own = np.zeros(len(pts), dtype=bool)
    bones = OWN.get(obj.name, ())
    if bones is None:
        own[:] = True
    elif bones:
        names = {g.index: g.name for g in obj.vertex_groups}
        for v in obj.data.vertices:
            total = sum(g.weight for g in v.groups) or 1.0
            share = sum(g.weight for g in v.groups if names.get(g.group, "").startswith(bones)) / total
            own[v.index] = share >= OWN_WEIGHT
    gap = np.zeros(len(pts), dtype=bool)
    if obj.name in GAPS:
        rig = bpy.data.objects[RIG]
        near, reach = GAPS[obj.name]
        for name in near:
            bone = rig.data.bones[name]
            a, b = np.array(rig.matrix_world @ bone.head_local), np.array(rig.matrix_world @ bone.tail_local)
            t = np.clip((pts - a) @ (b - a) / max(float((b - a) @ (b - a)), 1e-12), 0.0, 1.0)
            gap |= np.linalg.norm(pts - (a + t[:, None] * (b - a)), axis=1) <= reach
    return own, gap & ~own


def views():
    """Directions from him toward the game's camera (VIEWS), world."""
    out = []
    for e in VIEWS["elevations"]:
        ce, se = math.cos(math.radians(e)), math.sin(math.radians(e))
        for k in range(VIEWS["sides"]):
            a = 2 * math.pi * k / VIEWS["sides"]
            out.append(Vector((ce * math.sin(a), -ce * math.cos(a), se)))
    return out


def through(p, n, tree, own):
    """The vertex comes out through the armour (THROUGH; tree: the armour's BVH, own: its own mesh's, whose far side
    it must reach first if it is inside)."""
    if tree.ray_cast(p + n * 0.001, n, THROUGH["over"])[0] is not None:
        return False
    hit = tree.ray_cast(p - n * 0.001, -n, THROUGH["under"])
    return hit[0] is not None and own.ray_cast(p - n * 0.003, -n, max(hit[3] - 0.002, 1e-6))[0] is None


def seen(p, n, tree, dirs):
    """The game's camera sees the point (normal n) past the armour from one of dirs."""
    o = p + n * 0.001
    return any(n.dot(d) > 0.0 and tree.ray_cast(o, d, 3.0)[0] is None for d in dirs)


def shown_mask(obj, tree):
    """Which of the body object's vertices stay shown under the armour (rest pose; tree: the armour's BVH). A gap's
    face shows whole when the camera sees any of it (its corners, its middle or halfway to a corner), as his body's
    faces are large."""
    pts, nor = _rest_world(obj)
    mine = _tree([obj])
    own, gap = candidates(obj, pts)
    if obj.name in EYES:
        return own
    shown = own.copy()
    if gap.any():
        dirs = views()
        inv_t = np.linalg.inv(np.array(obj.matrix_world)[:3, :3])
        for f in obj.data.polygons:
            vs = list(f.vertices)
            if not gap[vs].any() or shown[vs].all():
                continue
            fn = np.array(f.normal) @ inv_t
            fn = Vector((fn / max(np.linalg.norm(fn), 1e-12)).tolist())
            c = pts[vs].mean(0)
            samples = [(Vector(pts[v]), Vector(nor[v])) for v in vs] + [(Vector(c.tolist()), fn)]
            samples += [(Vector(((c + pts[v]) / 2).tolist()), fn) for v in vs]
            if any(seen(p, n, tree, dirs) for p, n in samples):
                shown[vs] = True
    for i in np.nonzero(shown)[0]:
        if through(Vector(pts[i]), Vector(nor[i]), tree, mine):
            shown[i] = False
    return shown


def _bone_weights(obj, i):
    names = {g.index: g.name for g in obj.vertex_groups if g.name != GROUP}
    return {names[g.group]: g.weight for g in obj.data.vertices[i].groups if g.group in names}


def throat(rig, coll):
    """His throat's skin over the notch (THROAT), a new object on his rig, deformed by it; and its size."""
    T = THROAT
    head, body = bpy.data.objects[HEAD_MESH], bpy.data.objects[BODY_MESH]
    to_rig = np.array(rig.matrix_world.inverted())
    hp = _rest_world(head)[0] @ to_rig[:3, :3].T + to_rig[:3, 3]
    bp = _rest_world(body)[0] @ to_rig[:3, :3].T + to_rig[:3, 3]
    reach = T["half_width"] + T["column"]
    hf = (np.abs(hp[:, 0]) <= reach) & (hp[:, 1] < T["front"]) & (hp[:, 2] < T["top"])
    bf = (np.abs(bp[:, 0]) <= reach) & (bp[:, 1] < T["front"]) & (bp[:, 2] > T["bottom"]) & (bp[:, 2] < T["top"])
    cols = []
    for x in np.linspace(-T["half_width"], T["half_width"], T["columns"]):
        hi = np.nonzero(hf & (np.abs(hp[:, 0] - x) < T["column"]))[0]
        lo = np.nonzero(bf & (np.abs(bp[:, 0] - x) < T["column"]))[0]
        if len(hi) and len(lo):
            cols.append((hi[hp[hi, 2].argmin()], lo[bp[lo, 2].argmax()]))
    verts, weights = [], []
    for u, low in cols:
        wu, wl = _bone_weights(head, u), _bone_weights(body, low)
        verts.append((hp[u] + np.array([0.0, T["tuck"], T["tuck"]])).tolist())
        weights.append(wu)
        for r in range(T["rows"] + 1):
            t = r / T["rows"]
            verts.append(((1 - t) * hp[u] + t * bp[low]).tolist())
            weights.append({b: (1 - t) * wu.get(b, 0.0) + t * wl.get(b, 0.0) for b in set(wu) | set(wl)})
    k = T["rows"] + 2
    faces = [(c * k + r, (c + 1) * k + r, (c + 1) * k + r + 1, c * k + r + 1)
             for c in range(len(cols) - 1) for r in range(k - 1)]
    me = bpy.data.meshes.new("Varangian_Armour_Throat_Mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    if sum(p.normal.y for p in me.polygons) > 0:                        # facing out of his throat, forward
        me.flip_normals()
    for p in me.polygons:
        p.use_smooth = True
    centre = cols[len(cols) // 2][0]                                     # his head's skin as at the throat
    loop = next(lp for lp in head.data.loops if lp.vertex_index == centre)
    face = next(p for p in head.data.polygons if loop.index in range(p.loop_start, p.loop_start + p.loop_total))
    me.materials.append(head.material_slots[face.material_index].material)
    for layer in head.data.uv_layers:
        uv = me.uv_layers.new(name=layer.name)
        uv.data.foreach_set("uv", list(layer.data[loop.index].uv) * len(me.loops))
    me["gear_model"] = KEY
    obj = bpy.data.objects.new("Varangian_Armour_Throat", me)
    coll.objects.link(obj)
    obj.parent = rig
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = Matrix.Identity(4)
    for i, w in enumerate(weights):
        for bone, v in w.items():
            if v > 0.0:
                group = obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
                group.add([i], v, "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = rig
    obj["gear_model"] = KEY
    return obj, {"columns": len(cols), "gap_m": round(float(max(hp[u, 2] - bp[low, 2] for u, low in cols)), 3)}


def _load(path, rig, coll, keep=lambda obj: True):
    """A prepared gear file's objects, linked beside the rig and deformed by it (the ones keep() refuses are left
    out)."""
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: run its art/varangian/gear/prepare_*.py")
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = []
    for obj in dst.objects:
        if not keep(obj):
            bpy.data.objects.remove(obj)
            continue
        coll.objects.link(obj)
        obj.parent = rig
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_basis = Matrix.Identity(4)
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = rig
        obj.hide_render = obj.hide_viewport = False
        objs.append(obj)
    return objs


def aventail(objs):
    """The helmet's aventail (its coif and mail rings) among the worn objects."""
    return [o for o in objs if o.get("helmet_part") == "aventail"]


def wear_armour(helmet=HELMET, with_aventail=True):
    """Link the prepared armour and helmet (helmet: its key, or None) to the rig (Armature modifiers), hide the
    outfit they replace, and hide of his body only what they cover; what shows of his arms is in the gloves'
    leather. Returns the worn objects."""
    if _WORN:
        return _WORN["objects"]
    rig = bpy.data.objects[RIG]
    coll = rig.users_collection[0]
    objs = _load(FILE, rig, coll)
    if helmet:
        objs += _load(PREPARED / f"{helmet}.blend", rig, coll,
                      lambda obj: with_aventail or obj.get("helmet_part") != "aventail")
    bpy.context.view_layer.update()
    hidden = {}
    for name in HIDDEN:
        obj = bpy.data.objects.get(name)
        if obj is not None:
            hidden[name] = obj.hide_render
            obj.hide_render = True
    tree = _tree(objs)
    shown, masked, kept = {}, [], {}
    for name in BODY:
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        keep = shown_mask(obj, tree)
        shown[name] = {"vertices": len(keep), "shown": int(keep.sum())}
        kept[name] = keep
        group = obj.vertex_groups.new(name=GROUP)
        group.add([int(i) for i in np.nonzero(keep)[0]], 1.0, "REPLACE")
        mask = obj.modifiers.new(MASK, "MASK")
        mask.vertex_group = GROUP
        obj.modifiers.move(len(obj.modifiers) - 1, 0)                    # before the Armature modifier
        masked.append(name)
    neck, neck_fit = throat(rig, coll)
    glove = glove_material()
    arms = bpy.data.objects[GLOVED]
    slots = []
    for i, slot in enumerate(arms.material_slots):
        slots.append((i, slot.link))
        slot.link = "OBJECT"
        slot.material = glove
    _WORN.update({"objects": objs, "hidden": hidden, "masked": masked, "slots": slots, "shown": shown, "kept": kept,
                  "throat": neck, "throat_fit": neck_fit, "keys": [KEY] + ([helmet] if helmet else [])})
    return objs


def strip_armour():
    """Before any save: the armour's and helmet's objects and his throat's patch, their meshes, materials and images
    out of bpy.data; the outfit, his body's materials, vertex groups and modifiers as they were."""
    if not _WORN:
        return
    for name, was in _WORN["hidden"].items():
        bpy.data.objects[name].hide_render = was
    arms = bpy.data.objects[GLOVED]
    for i, link in _WORN["slots"]:
        arms.material_slots[i].material = None
        arms.material_slots[i].link = link
    for name in _WORN["masked"]:
        obj = bpy.data.objects[name]
        if MASK in obj.modifiers:
            obj.modifiers.remove(obj.modifiers[MASK])
        if GROUP in obj.vertex_groups:
            obj.vertex_groups.remove(obj.vertex_groups[GROUP])
    for obj in _WORN["objects"] + [_WORN["throat"]]:
        bpy.data.objects.remove(obj, do_unlink=True)
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in [b for b in blocks if b.get("gear_model") in _WORN["keys"]]:
            blocks.remove(block)
    _WORN.clear()
