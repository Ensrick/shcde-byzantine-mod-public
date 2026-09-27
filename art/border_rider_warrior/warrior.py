"""The Border Rider in den4ikk669's warrior outfit at render time (prepare_warrior.py), over Sol's Border Rider scene
(art/border_rider/, only read: its builders make the scene, the kit and the poses; nothing of Sol's is edited or
saved). A review only: the outfit is not in his atlas.

  import warrior
  warrior.wear(sc, kit, string)     # after build_mounted.build_kit(sc, rider, hr, back_z, bow, string)
  warrior.drape(sc, kit)            # each frame, once the horse and the rider are posed, before a render

wear():
- the outfit on his rig (its Armature modifier); his head, eyes, brows, body, legs and feet hidden: the model's own
  head, face, beard and hood are his. His arms show only his hands (HAND_SHOW), which keep the grips.
- the felt cap hidden (the model's helmet and hood replace it);
- the cavalry recurve bow (art/shared_gear/recurve_bow, BORDER_RIDER.md) on Sol's bow object: its string braced over
  the recurves (a child of the bow) where the bow was built with its string, or through string_mesh() per frame;
- the slung spear's ties re-found on the outfit's back, so the spear rides off the mail, not his hidden body.
drape(): the tunic and then the mail below the belt ("Warrior_Skirt", 0 at the belt to 1 at the hem) pushed out of the
horse, the tack, the outfit's own trousers and boots, and the ground (DRAPE), the mail also kept outside the draped
tunic (LAYER); the pushes are smoothed along the skirt so it moves as one semi-rigid piece; the result is shown on a
display copy, the skinned outfit hidden from the render.
tint(team): the tunic (team colour) in a team's colour for the reviews, or neutral for the atlas's colour pass.
strip() takes it all off before any save (the model's licence forbids passing it on).
"""

import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parent
FILE = HERE / "_source" / "prepared" / "warrior.blend"
KEY = "den4ikk669_warrior"
sys.path.insert(0, str(ART / "shared_gear" / "recurve_bow"))
import recurve_bow as rb  # noqa: E402

HIDE_BODY = ("Male_Peasant_Body", "Male_Peasant_Legs", "Male_Peasant_Feet", "CC0_Head_Only", "CC0_Eyes", "CC0_Eyebrows")
ARMS = "Male_Peasant_Arms"
HAND_BONES = ("hand_", "index_", "middle_", "ring_", "pinky_", "thumb_")
HAND_SHOW = 0.35                        # his arms' vertices show where their hands' weight is at least this
LEGS = ("trousers", "boot", "wraps")    # the outfit's own legs: the skirt stays outside them
# the drape: clearance (m) off the horse, the tack and the trousers; off the ground; passes; smoothing iterations
DRAPE = {"clear": 0.012, "ground": 0.01, "passes": 10, "smooth": 6}
UP = Vector((0.0, 0.0, 1.0))
LAYER = 0.005                           # m: the mail kept this far outside the draped tunic
STRING_R = 0.0045                       # br_common.string_mesh's radius
_STATE = {}


def _append():
    if "source" not in _STATE:
        if not FILE.exists():
            raise FileNotFoundError(f"{FILE} is missing: run art/border_rider_warrior/prepare_warrior.py (NOTES.md)")
        with bpy.data.libraries.load(str(FILE), link=False) as (src, dst):
            dst.objects = list(src.objects)
        obj = dst.objects[0]
        obj.use_fake_user = False
        bpy.context.scene.collection.objects.link(obj)
        _STATE["source"] = obj
        print(f"## warrior outfit: {obj.name} from {FILE.name} ({obj.data.get('gear_source')})", flush=True)
    return _STATE["source"]


def _tube(points, radius, segments=4):
    import br_common as br
    bm = bmesh.new()
    br.add_tube(bm, points, radius, segments=segments)
    return bm


def string_path_mesh(bow_m, nock):
    """The cavalry bow's string through `nock` (both in the frame of `bow_m`, the bow's matrix in that frame), over
    the recurves (rb.string_path), as a mesh in that frame."""
    inv = bow_m.inverted()
    pts, k = rb.string_path("cavalry", inv @ Vector(nock))
    world = [bow_m @ p for p in pts]
    bm = _tube(world[:k + 1], STRING_R)
    other = _tube(world[k:], STRING_R)
    me = bpy.data.meshes.new("tmp_string")
    other.to_mesh(me)
    other.free()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    return bm


def wear(sc, kit, string=True):
    import br_common as br
    import build_mounted as bm_
    obj = _append()
    obj.parent = sc.rig
    obj.matrix_parent_inverse = Matrix.Identity(4)
    if not any(m.type == "ARMATURE" for m in obj.modifiers):
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = sc.rig
    for name in HIDE_BODY:
        if name in bpy.data.objects:
            bpy.data.objects[name].hide_render = True
    kit["cap"].hide_render = True
    arms = bpy.data.objects[ARMS]                          # his hands only
    ix = {g.index: g.name for g in arms.vertex_groups}
    show = []
    for v in arms.data.vertices:
        if sum(g.weight for g in v.groups if ix.get(g.group, "").startswith(HAND_BONES)) >= HAND_SHOW:
            show.append(v.index)
    grp = arms.vertex_groups.get("Warrior_Hands") or arms.vertex_groups.new(name="Warrior_Hands")
    grp.add(show, 1.0, "REPLACE")
    mask = arms.modifiers.get("Warrior_Hands_Only") or arms.modifiers.new("Warrior_Hands_Only", "MASK")
    mask.vertex_group = "Warrior_Hands"
    # the cavalry bow on Sol's bow object (the same bow space), its string braced over the recurves
    bow = kit["bow"]
    rb.use_model(bow, "bow", "cavalry")
    bow["string_ends"] = [list(v) for v in rb.string_nocks("cavalry")]
    if string:
        rest = rb.rest_string("cavalry")
        s = br.mesh_object("Warrior_Bow_String", _tube(rest, STRING_R), br.material("br_string", "string"))
        s.parent = bow
        s.matrix_parent_inverse = Matrix.Identity(4)
        kit["bow_string"] = s
    # the slung spear's ties on the outfit's back (his rest pose)
    rest_pose = br.Pose(sc.rig).fk({})
    bm_.apply_rider(sc, rest_pose)
    bpy.context.view_layer.update()
    kit["anchors"] = br.spear_anchors(bm_.tree_of([obj]), rest_pose)
    # the display copy the drape writes into
    disp = bpy.data.objects.new("Warrior_Outfit_Draped", obj.data.copy())
    disp.data.name = "Warrior_Outfit_Draped_Mesh"
    disp.data["gear_model"] = KEY
    bpy.context.scene.collection.objects.link(disp)
    disp.parent = sc.rig
    disp.matrix_parent_inverse = Matrix.Identity(4)
    disp.hide_render = True
    _STATE.update(display=disp, kit=kit)
    me = obj.data
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", e)
    g = obj.vertex_groups["Warrior_Skirt"].index
    depth = np.zeros(len(me.vertices))
    for v in me.vertices:
        for vg in v.groups:
            if vg.group == g:
                depth[v.index] = vg.weight
    role = np.zeros(len(me.polygons), dtype=int)
    me.attributes["role"].data.foreach_get("value", role)
    names = [m.name.split(".")[0].split("_", 1)[-1].lower() for m in me.materials]      # Warrior_Trousers -> trousers
    leg_faces = [p.index for p in me.polygons if names[role[p.index]] in LEGS]
    tunic_faces = [p.index for p in me.polygons if names[role[p.index]] == "tunic"]
    vrole = np.full(len(me.vertices), "", dtype=object)
    for p in me.polygons:
        for v in p.vertices:
            vrole[v] = names[role[p.index]]
    skirt = depth > 0.0
    _STATE.update(edges=e.reshape(-1, 2), depth=depth, leg_faces=leg_faces, tunic_faces=tunic_faces,
                  skirt_tunic=np.nonzero(skirt & (vrole == "tunic"))[0], skirt_mail=np.nonzero(skirt & (vrole == "mail"))[0])
    sc.body.append(obj)
    kit["objects"] += [obj, disp]
    return obj


def _evaluated(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    m = np.array(obj.matrix_world)
    world = co @ m[:3, :3].T + m[:3, 3]
    ev.to_mesh_clear()
    return world


def _tree_of(objs):
    import build_mounted as bm_
    return bm_.tree_of([o for o in objs if o is not None])


def _push_out(ids, world, trees, gz, clear, depth, edges):
    """Offsets (n, 3) that move the vertices `ids` out of `trees` (clear m off them) and above `gz`, in passes, the
    pushes smoothed along `edges` between them (semi-rigid) and faded out toward the belt. Returns them and the
    largest push."""
    offset = np.zeros_like(world)
    member = np.zeros(len(world), dtype=bool)
    member[ids] = True
    e = edges[member[edges[:, 0]] & member[edges[:, 1]]]
    deg = np.bincount(e.ravel(), minlength=len(world)).astype(float)
    most = 0.0
    for _ in range(DRAPE["passes"]):
        push = np.zeros_like(world)
        for i in ids:
            p = Vector((world[i] + offset[i]).tolist())
            best = [Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))]      # (the horse and tack, the rest)
            for tree, c, first in trees:
                hit = tree.find_nearest(p, 0.25)
                if hit[0] is None:
                    continue
                d = (p - hit[0]).dot(hit[1])
                if d < c:
                    need = hit[1] * (c - d)
                    if d < 0.0:                             # inside: out along its normal, or up over it if nearer
                        top = tree.ray_cast(p, UP, 0.4)
                        if top[0] is not None and top[0].z - p.z + c < need.length:
                            need = UP * (top[0].z - p.z + c)
                    k = 0 if first else 1
                    if need.length > best[k].length:
                        best[k] = need
            # the horse and the tack win: under the seat the skirt goes up into his (hidden) seat, not the saddle
            best = best[0] if best[0].length > 0.0 else best[1]
            if p.z + best.z < gz:
                best.z = gz - p.z
            push[i] = best
        # thin tack (the cantle, the flaps' edges): an edge of the skirt through it lifts both its ends over it
        for a, b in e:
            pa, pb = Vector((world[a] + offset[a]).tolist()), Vector((world[b] + offset[b]).tolist())
            seg = pb - pa
            if seg.length < 1e-6:
                continue
            for tree, c, first in trees:
                if not first:
                    continue
                hit = tree.ray_cast(pa, seg.normalized(), seg.length)
                if hit[0] is None:
                    continue
                top = tree.ray_cast(Vector((hit[0].x, hit[0].y, hit[0].z + 0.5)), -UP, 0.6)
                if top[0] is None:
                    continue
                for i, p in ((a, pa), (b, pb)):
                    lift = top[0].z + c - p.z
                    if lift > push[i][2]:
                        push[i][2] = lift
        for _k in range(DRAPE["smooth"]):
            acc = np.zeros_like(push)
            np.add.at(acc, e[:, 0], push[e[:, 1]])
            np.add.at(acc, e[:, 1], push[e[:, 0]])
            mean = np.where(deg[:, None] > 0, acc / np.maximum(deg[:, None], 1), push)
            push = 0.5 * push + 0.5 * mean
        push *= np.clip(depth * 4.0, 0.0, 1.0)[:, None]
        offset += push
        most = max(most, float(np.linalg.norm(push, axis=1).max()))
    return offset, most


def drape(sc, kit, ground=None):
    """Push the skirt out of the horse, the tack, its own legs and the ground, the tunic first and the mail then kept
    outside it (LAYER m); show it on the display copy. Returns the largest push (m)."""
    import horse_common as hc
    src, disp = _STATE["source"], _STATE["display"]
    world = _evaluated(src)
    depth, edges = _STATE["depth"], _STATE["edges"]
    me = src.data

    def tree(faces, co):
        tris = []
        for f in faces:
            v = me.polygons[f].vertices
            tris += [(v[0], v[i], v[i + 1]) for i in range(1, len(v) - 1)]
        return BVHTree.FromPolygons(co.tolist(), tris, all_triangles=True)
    clear = DRAPE["clear"]
    trees = [(_tree_of([sc.horse_mesh]), clear, True), (_tree_of([kit.get("tack")]), clear, True),
             (tree(_STATE["leg_faces"], world), clear, False)]
    gz = (hc.GROUND_Z if ground is None else ground) + DRAPE["ground"]
    tunic, mail = _STATE["skirt_tunic"], _STATE["skirt_mail"]
    off_t, most_t = _push_out(tunic, world, trees, gz, clear, depth, edges)
    draped = world + off_t
    off_m, most_m = _push_out(mail, world, trees + [(tree(_STATE["tunic_faces"], draped), LAYER, False)], gz, clear,
                              depth, edges)
    final = world + off_t + off_m
    inv = np.array(disp.matrix_world.inverted())
    local = final @ inv[:3, :3].T + inv[:3, 3]
    disp.data.vertices.foreach_set("co", local.reshape(-1))
    disp.data.update()
    src.hide_render, disp.hide_render = True, "parts" in _STATE
    for part, index in _STATE.get("parts", {}).values():         # (build_parts: the same draped points, per part)
        part.data.vertices.foreach_set("co", local[index].reshape(-1))
        part.data.update()
    skirt_faces = [p.index for p in me.polygons if all(depth[v] > 0.0 for v in p.vertices)]
    draped_t = tree(skirt_faces, final)
    _STATE["crossings"] = {"skirt_horse": len(draped_t.overlap(trees[0][0])), "skirt_tack": len(draped_t.overlap(trees[1][0]))}
    return max(most_t, most_m)


def crossings():
    """The last drape's triangle pairs: the skirt against the horse and against the tack."""
    return dict(_STATE.get("crossings", {}))


PARTS = {"upper": "Warrior_Part_Upper", "skirt_l": "Warrior_Part_Skirt_L", "skirt_r": "Warrior_Part_Skirt_R",
         "leg_l": "Warrior_Part_Leg_L", "leg_r": "Warrior_Part_Leg_R"}


def build_parts():
    """The draped outfit as five objects for his atlas's two layers (layer_split.py): each side's skirt (the mail's and
    the tunic's faces below the belt) and each leg (trousers, wraps, boot), by his rest pose's x (+ his left), and the
    rest (the upper body). Each is the display copy's faces of that part, its points copied from the display after
    every drape; the display copy then stays hidden. Returns {part: object}."""
    disp, src = _STATE["display"], _STATE["source"]
    me = disp.data
    depth, legs = _STATE["depth"], set(_STATE["leg_faces"])
    rest = np.empty(len(src.data.vertices) * 3)
    src.data.vertices.foreach_get("co", rest)
    rest = rest.reshape(-1, 3)
    faces = {k: [] for k in PARTS}
    for p in me.polygons:
        side = "_l" if rest[list(p.vertices), 0].mean() > 0.0 else "_r"
        if p.index in legs:
            faces["leg" + side].append(p.index)
        elif all(depth[v] > 0.0 for v in p.vertices):
            faces["skirt" + side].append(p.index)
        else:
            faces["upper"].append(p.index)
    parts = {}
    for key, name in PARTS.items():
        bm = bmesh.new()
        bm.from_mesh(me)
        layer = bm.verts.layers.int.new("display_index")
        for v in bm.verts:
            v[layer] = v.index
        keep = set(faces[key])
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
        index = np.array([v[layer] for v in bm.verts])
        pm = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(pm)
        bm.free()
        for m in me.materials:
            pm.materials.append(m)
        pm["gear_model"] = KEY
        obj = bpy.data.objects.new(name, pm)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = disp.parent
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj["warrior_part"] = key
        parts[key] = (obj, index)
    _STATE["parts"] = parts
    disp.hide_render = True
    return {k: o for k, (o, _i) in parts.items()}


def team_materials():
    """The outfit's team-colour materials (prepare_warrior.TEAM: the tunic, its skirt, hem and sleeves)."""
    return [m for m in _STATE["source"].data.materials if m is not None and m.get("team_colour")]


def tint(team):
    """The team-colour materials in a team's colour as the game's shader shows it (chi_rho_shield.tint_of), or neutral
    (None: the atlas's colour pass)."""
    import chi_rho_shield as cs
    rgb = cs.tint_of(team)
    for mat in team_materials():
        mat.diffuse_color = (*rgb, 1.0)
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1.0)


def strip():
    """Before saving any .blend: the outfit, its display copy and parts and the cavalry bow's model data leave
    bpy.data."""
    for obj, _index in _STATE.pop("parts", {}).values():
        bpy.data.objects.remove(obj)
    for name in ("source", "display"):
        obj = _STATE.pop(name, None)
        if obj is not None:
            bpy.data.objects.remove(obj)
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in [b for b in blocks if b.get("gear_model") == KEY]:
            blocks.remove(block)
    rb.strip_models()
