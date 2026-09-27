"""The Cataphract on the Knight carrier (art/hoplite/CARRIER_KNIGHT.md), a quality placeholder: the scene,
the kit and the solves shared by this folder's builders.

The rider is Sol's Cataphract outfit (art/outfits/outfit_cataphract.blend: the uniform-scale base in dark
steel lamellar and a mail gorget; its fitted helmet is hidden). Each builder opens that file, which is only
read. The horse, its gaits, the saddle, the seat and the two-bone limbs are the Border
Rider's (art/border_rider/br_common.py and build_mounted.py, the calibrated seat in its data/mounted.json)
and the horse folder's (art/horse/), imported read only. Added here:
- barding: a lamellar caparison on the Quaternius horse in rows of steel plates on dark lines: a shell
  12 mm off its neck, body and haunches that deforms with it (open under the saddle and behind), and a long
  skirt of flat panels hung on hinges from it over the flanks and the chest to about the knees, parted at the
  back for the tail and hindquarters, semi-rigid (each panel a damped pendulum on its hinge, pushed out by the
  horse's skin; Skirt);
- the helmet: sheffrator's pointed helmet with a face mask and a scale aventail (b3/gear), fitted to the head,
  and its team-coloured horse-hair plume from the finial (two damped pendulums; Plume);
- the two families' weapons (the Knight draws even unit indices from family A, odd ones from family B):
  family A the author's ornate mace (art/cataphract/gear), family B a 3.3 m lance with a triangular pennon in
  the team colour;
- the reins in the left fist over the pommel.
"""

import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
ART = HERE.parent.parent
sys.path.insert(0, str(ART / "border_rider"))
import br_common as br  # noqa: E402
import build_mounted as bm  # noqa: E402
sys.path.insert(0, str(HERE.parent / "gear"))
import cat_gear  # noqa: E402
sys.path.insert(0, str(HERE / "gear"))
import cat_helmet  # noqa: E402

hc = br.hc
hc.WORK, hc.REVIEW = HERE / "_work", HERE / "review"      # this process renders into art/cataphract/b3/
_setup_render = hc.setup_render


def _review_render(transparent=True):
    """horse_common's review set-up with Workbench's specular highlights on, so the metal shines in the sheets and
    movies as it does in the atlas (Cycles; the author: "All the troops helmets should look metallic")."""
    _setup_render(transparent)
    bpy.context.scene.display.shading.show_specular_highlight = True


hc.setup_render = _review_render
DATA = HERE / "data"
UP = Vector((0.0, 0.0, 1.0))
NORENDER = os.environ.get("CAT_NORENDER") == "1"      # the builders' checks only: no renders, no data written
# the outfit keeps its lamellar and mail; its helmet (sheffrator's replaces it), the Hoplite's shield and spear and
# the ground are hidden
br.HIDE = ("Byzantine_Fitted_Helmet", "Byzantine_Left_Forearm_Shield", "Shield_Band_lower_Rivet",
           "Shield_Band_upper_Rivet", "Shield_Leather_Forearm_Band", "Byzantine_Right_Hand_Spear", "Ground")

MACE_GRIP = 0.12                            # the mace's grip, from its butt (the ornate mace, cat_gear)
LANCE_LEN, LANCE_GRIP = 3.30, 1.05          # the lance: the Border Rider's spear stretched; the fist near its balance
# the pennon, triangular and all team colour, 22 % smaller than the swallow-tailed one it replaces (hoist 0.26 m,
# fly 0.48 m); lashed to the shaft just under the blade (the stretched spear's blade is the top 0.385 m; the old
# pennant hung on the blade itself, its top 0.16 m below the tip)
PENNANT_SCALE = 0.78
PENNANT_HOIST, PENNANT_FLY = 0.26 * PENNANT_SCALE, 0.48 * PENNANT_SCALE     # 0.20 m along the shaft, 0.37 m out
PENNANT_TIP, PENNANT_RIPPLE = 0.75, 0.025 * PENNANT_SCALE                   # the point's height up the hoist
PENNANT_AT = 0.40 + PENNANT_HOIST          # the hoist's foot, this far below the lance's tip (its top 0.40 m below)
# carry poses in the saddle frame (x left, y back, z up): where the fist holds, and the shaft's directions
# tried (clear of rider, horse and barding, the panels swinging through both gaits too, then the straightest
# wrist, cat_common.calibrate)
CARRY = {"A": (Vector((-0.27, -0.30, 0.28)),                                   # mace upright at the right hip
               [Vector((dx, dy, 1.0)).normalized() for dx in (-0.4, -0.15, 0.1) for dy in (-0.5, -0.2, 0.1)]),
         "B": (Vector((-0.36, -0.28, 0.40)),                                   # lance upright, butt by the right foot
               [Vector((dx, dy, 1.0)).normalized() for dx in (-0.03, 0.02, 0.07) for dy in (-0.16, -0.10, -0.05, 0.05, 0.12)])}
# the left fist over the pommel, thumb up: its channel axis within 45 deg of straight up
REIN_FIST = (Vector((0.08, -0.34, 0.27)),
             [Vector((0.0, 0.0, 1.0))] + [Vector((math.cos(math.radians(e)) * math.cos(math.radians(a)),
                                                  math.cos(math.radians(e)) * math.sin(math.radians(a)),
                                                  math.sin(math.radians(e))))
                                          for e in (45.0, 57.5, 70.0, 82.5) for a in range(0, 360, 30)])
ROLLS = [float(r) for r in range(0, 360, 15)]
HANDS_FOLLOW = 0.8                          # the fists ride the chest's bounce, as the Border Rider's bow hand
SWIVELS = [float(s) for s in range(-120, 121, 15)]
FAMILIES = {"A": "mace (even unit index)", "B": "lance with a pennant (odd unit index)"}

BARDING = ((0.05, 0.05, 0.06), (0.34, 0.36, 0.39), (0.30, 0.16, 0.08))        # the lines, the plates, the hem
BARDING_ROW, BARDING_HEM = 0.08, 0.95       # plate rows 8 cm high (4.6 px at 57.37 px/m); leather below 0.95 m
BARDING_LINE = 0.025                        # a dark line under each row of plates (None: dark and light rows alike)
BARDING_REAR = (0.56, 1.20)                 # the shell leaves the buttocks free: behind this y, below this height

# the long skirt (author, 2026-09-27: "hang long over the flanks and the front with a parting on the back side
# for the tail and behind"; "It will need basic physics, semi-rigid"): flat lamellar panels hung by their top
# edges from a line round the flanks and the chest, open at the back
SKIRT_HEM = 0.55            # the hem's height at rest, about the knees (front knee 0.48 m, hock 0.54 m); the
                            # shell's rows run on down the skirt (0.95 - 5 x 0.08)
SKIRT_TOP = ((-0.55, 1.08), (-0.40, 1.03), (0.10, 1.01), (0.30, 1.08), (0.62, 1.17))   # the top line: (y, height)
SKIRT_FRONT_Y = -0.55       # the chest's arc is centred here; the flanks run from it back to the parting
SKIRT_REAR = 0.62           # each flank's skirt ends here: behind it the tail and hindquarters are free
SKIRT_OFF, SKIRT_FLARE = 0.035, 0.04        # the top line off the skin; the hem hangs this much further out
SKIRT_PANELS = (4, 4, 4)    # panels on the left flank, round the chest, on the right flank
SKIRT_OVERLAP, SKIRT_STAGGER = 0.03, 0.006  # each panel runs past its neighbours; every other one sits further out
SKIRT_THICK, SKIRT_EDGE = 0.008, 0.03       # the lamellar's thickness; the leather edge along the hem
# semi-rigid physics, the Border Rider's slung-spear pendulum (br_common.simulate_spear) on a hinge: each panel
# a flat rigid plate swinging about its top edge, a damped spring toward its hang as the body carries it, with
# gravity and the hinge's acceleration; the horse's skin (its legs) pushes it out, SKIN_CLEAR behind the panel
PANEL_HZ, PANEL_DAMPING = 3.0, 0.4          # above the gaits' second harmonic (2.5 Hz), so the loops do not ring
PHYS_CYCLES, PHYS_STEPS = 8, 384            # a loop is run this many times round, this many steps a cycle
GAIT_ACTIONS, GAIT_SAMPLES = ("Horse_Walk", "Horse_Canter"), 32   # cat_ride's loops (Stage.gait_physics)
SKIN_CLEAR = 0.015                          # m: the skin stays this far behind a panel
SKIRT_FLARE_MAX = 30.0                      # deg: a panel over the skin at rest (the shoulders) flares out this far at most
GRAVITY = Vector((0.0, 0.0, -9.81))

# the helmet (author, 2026-09-27): "give it a point with a team colored horse-hair plume with physics as well";
# "The cataphracts face should be covered by the chainmail skirt on the helmet"; then the author's download,
# sheffrator's "Medieval mace, shield and helmet." (Sketchfab, CC BY 4.0; b3/gear/NOTES.md): its pointed helmet with
# a face mask and a scale aventail replaces Sol's (hidden, never edited). Fitted to the rider's head in its rest pose:
# the model's point between the mask's eyes ("eye", the model's frame) goes to the rider's eyes ("at": the skull's
# centre line, the eyes' front, their height) plus "offset", the helmet turned to the Head bone's axis, tipped
# forward by "tilt" deg and scaled uniformly. The aventail is lengthened round the back ("stretch", fading to none
# at the front) and flared toward its hem ("flare"; its radius about the model's "axis" x (1 + flare) at the hem),
# so the head clears it by 3 mm and it reaches the coat's collar over the nape.
HELMET = {"eye": (-0.005, -0.132, 0.152), "at": (-0.0034, -0.1064, 1.5333), "offset": (0.0, -0.05, 0.03),
          "scale": 1.05, "tilt": 12.0, "axis": (-0.005, -0.01), "rim": 0.158, "hem": -0.018,
          "stretch": 0.5, "flare": 0.2}
PLUME_LINKS = (0.15, 0.17)                  # m: the horse-hair's two lengths, from the socket
PLUME_REST = ((0.0, 0.75, -0.66), (0.0, 0.45, -0.89))       # their hang in the rest pose (the unit faces -y): sprung
                                            # back from the socket, then down the back of the helmet
PLUME_BODY = (0.6, 0.3)                     # each length's hang: this share carried by the head, the rest plumb
PLUME_HZ, PLUME_DAMPING = (2.2, 1.0), 0.6   # hair: sprung near the socket, loose below (gravity does most of the
                                            # hanging there), damped against spring and gravity so the loops settle
PLUME_SPREAD = ((0.012, 0.012), (0.030, 0.025), (0.045, 0.035))  # the tuft's half width and depth: socket, joint, end
# the helmet as a solid of revolution about a vertical axis through its bowl's centre (rest pose), its radius at
# each height from the helmet's mesh plus HEAD_CLEAR: the plume stays outside it
HEAD_CLEAR = 0.03
HEAD_PARTS = ("CC0_Head_Only", "CC0_Eyes", "CC0_Eyebrows")                      # the head under the helmet
COIF = (0.035, 0.030, 0.027)                                                     # its dark padded coif (linear)
TORSO_PARTS = ("Sol_Lamellar_Coat", "Sol_Lamellar_Plates", "Male_Peasant_Body", "Male_Peasant_Arms",
               "Byzantine_Mail_Gorget")                                        # what the aventail may press on
# team colour (runtime/preview/HOPLITE_TEAM_COLOUR.md): the in-game shader multiplies the sprite by
# (1 - m) + m x team, m = the mask's red x 0.76; the plume renders neutral for the atlas and in a sample colour
# for the reviews
TEAM_BASE, TEAM_MASK_STRENGTH = 0.67, 0.76  # the Hoplite's cloth albedo; the mask's red factor
TEAM_SAMPLE = (0.800, 0.109, 0.219)         # the game's palette 1 (preview_hoplite_team_colour.PALETTE)
# the metal's sheen (the author, 2026-09-27: "All the troops helmets should look metallic, I see we haven't got them
# all with that steel shien"). Cycles (the atlas) reads a material's Principled node, Workbench (the reviews) its
# viewport values, which default to 0 and 0.4: both are set, (metallic, roughness, tone). A material without a node
# tree gets a Principled one (Cycles renders a node-less material as plain diffuse). The tone scales the node's base
# colour for Cycles only (None: the prepared helmet has its tone in its own node tree), so the sprite rig's key light
# leaves glints, not blown patches, at the game's 57.37 px/m (pixels at 250 or more, both families at walk 0 and
# gallop 8, facings 1, 3, 5, 7): the barding's flat plates at 0.8 / 0.35 blew out in clusters of up to 62 pixels,
# at 0.6 / 0.45 and tone 0.65 in 6 pixels in two clusters; Sol's lamellar plates at his 0.83 / 0.30 and
# 0.80 / 0.36 blew out 176 pixels in clusters of up to 15, overridden here in our scene only (his file is never
# saved) to 0.6 / 0.45 at tone 0.5: 5 pixels, clusters of 2 at most. His mail keeps its own values (none blown),
# copied to the viewport.
SHEEN = {"Cataphract_Helmet_Steel": (0.9, 0.3, None), "Cataphract_Helmet_Scales": (0.9, 0.5, None),
         "br_iron": (0.9, 0.3, 1.0), "cat_barding_1": (0.6, 0.45, 0.65),
         "Sol_Lamellar_Light": (0.6, 0.45, 0.5), "Sol_Lamellar_Dark": (0.6, 0.45, 0.5)}
SHEEN_FROM_NODES = ("mail", "mail.001")


def material(name, rgb):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = tuple(rgb) + (1.0,)
    return mat


def metal_sheen():
    """SHEEN on the node (where the material has one; the tone on its base colour, from the base it first had) and
    in the viewport values; SHEEN_FROM_NODES' node values copied to their viewport values. Returns what each
    material now has."""
    out = {}
    for name in list(SHEEN) + list(SHEEN_FROM_NODES):
        mat = bpy.data.materials.get(name)
        if mat is None:
            continue
        if name in SHEEN and not mat.use_nodes:
            mat.use_nodes = True
            mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = tuple(mat.diffuse_color)
        bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.use_nodes and mat.node_tree else None
        if name in SHEEN:
            metallic, rough, tone = SHEEN[name]
            if bsdf is not None:
                bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metallic, rough
                base = bsdf.inputs["Base Color"]
                if tone is not None and not base.is_linked:
                    if "sheen_base" not in mat:
                        mat["sheen_base"] = list(base.default_value)
                    b = mat["sheen_base"]
                    base.default_value = (b[0] * tone, b[1] * tone, b[2] * tone, b[3])
        elif bsdf is not None:
            metallic, rough = bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value
        else:
            continue
        mat.metallic, mat.roughness = metallic, rough
        out[name] = (round(metallic, 3), round(rough, 3))
    return out


def frame_z(point, z, roll_deg, ref):
    """A frame at `point` with +Z along `z`, turned `roll_deg` about it from the reference axis `ref`."""
    z = Vector(z).normalized()
    x = Vector(ref) - z * Vector(ref).dot(z)
    if x.length < 1e-6:
        x = z.orthogonal()
    x.normalize()
    x = Quaternion(z, math.radians(roll_deg)) @ x
    return Matrix.Translation(Vector(point)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()


def blend(a, b, w):
    ta, qa, _ = a.decompose()
    tb, qb, _ = b.decompose()
    return Matrix.Translation(ta.lerp(tb, w)) @ qa.slerp(qb, w).to_matrix().to_4x4()


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


# --------------------------------------------------------------------------- props

def build_barding(sc, back_z, row=None, line=None, name="Cataphract_Barding"):
    """The caparison's shell (the long skirt below it is Skirt): the horse's mesh copied and pushed 12 mm out
    along its normals, kept on the neck, body and haunches, open under the saddle cloth and behind the
    hindquarters (BARDING_REAR: the parting); it keeps the horse's vertex groups and armature modifier, so it
    deforms with the horse. Rows of plates by height (the mesh is cut level at every row's edge, so the rows
    run straight), a leather hem along the lower edge."""
    row = BARDING_ROW if row is None else row
    line = BARDING_LINE if line is None else (line or None)
    src = sc.horse_mesh
    me = src.data.copy()
    me.name = f"{name}_Mesh"
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = src.parent
    obj.matrix_parent_inverse = src.matrix_parent_inverse.copy()
    obj.matrix_basis = src.matrix_basis.copy()
    arm = obj.modifiers.new("Armature", "ARMATURE")
    arm.object = next(m.object for m in src.modifiers if m.type == "ARMATURE")
    names = {g.index: g.name for g in src.vertex_groups}
    for g in src.vertex_groups:
        obj.vertex_groups.new(name=g.name)
    body = {"Torso", "Torso2", "Torso3", "Back", "BackLeg.L", "BackLeg.R", "FrontShoulder.L", "FrontShoulder.R",
            "Neck1", "Neck2", "Neck3"}
    keep = set()
    for v in me.vertices:
        if not v.groups:
            continue
        g = names[max(v.groups, key=lambda e: e.weight).group]
        p = v.co
        under_saddle = abs(p.x) < 0.21 and p.z > back_z - 0.09 and abs(p.y - br.SADDLE_Y) < 0.33
        behind = p.y > BARDING_REAR[0] and p.z < BARDING_REAR[1]
        if g in body and not under_saddle and not behind:
            keep.add(v.index)
    bm_ = bmesh.new()
    bm_.from_mesh(me)
    bm_.verts.ensure_lookup_table()
    bmesh.ops.delete(bm_, geom=[v for v in bm_.verts if v.index not in keep], context="VERTS")
    # the horse's faces are larger than a row: cut the mesh level at every row's edge (the new vertices
    # take interpolated weights), so each face lies in one row
    top = max(v.co.z for v in bm_.verts)
    cuts = [BARDING_HEM]
    while cuts[-1] < top:
        cuts += [cuts[-1] + line, cuts[-1] + row] if line else [cuts[-1] + row]
    for z in cuts:
        bmesh.ops.bisect_plane(bm_, geom=bm_.verts[:] + bm_.edges[:] + bm_.faces[:], dist=1e-5,
                               plane_co=(0.0, 0.0, z), plane_no=(0.0, 0.0, 1.0))
    bm_.normal_update()

    def band(f):
        z = f.calc_center_median().z
        if z < BARDING_HEM:
            return 2
        if f.normal.z > 0.8:                  # level tops (croup, crest) stay plain: no rings of lines
            return 1
        k, r = divmod(z - BARDING_HEM, row)
        return (0 if r < line else 1) if line else int(k) % 2

    rows = [band(f) for f in bm_.faces]       # by the rest height, before the offset
    for v in bm_.verts:
        v.co += v.normal * 0.012
    bm_.to_mesh(me)
    bm_.free()
    me.materials.clear()                     # (clearing the slots resets the faces' indices: set them after)
    for k, rgb in enumerate(BARDING):
        me.materials.append(material(f"cat_barding_{k}", rgb))
    me.polygons.foreach_set("material_index", rows)
    me.update()
    return obj


def build_mace():
    """Family A's mace: the author's ornate mace (art/cataphract/gear/cat_gear.py, NOTES.md), 0.792 m, butt at the
    origin, +Z up the haft; CATAPHRACT_MACE=procedural builds the old flanged mace. The model must never reach a
    saved .blend: cat_gear.strip_models() before any save."""
    return cat_gear.ornate_mace("Cataphract_Mace")


def build_lance():
    """The lance: the Border Rider's spear (leaf blade, butt spike, 18 mm shaft) stretched to 3.3 m."""
    lance = br.build_spear()
    lance.name = "Cataphract_Lance"
    lance.data.transform(Matrix.Scale(LANCE_LEN / br.SPEAR_LEN, 4, Vector((0.0, 0.0, 1.0))))
    return lance


def build_pennant():
    """The lance's pennon (author, 2026-09-27: "make the pennant on the cataphract's lance triangular and make it
    100% team colored"; "A little smaller too"): one tapering triangle of cloth, PENNANT_HOIST along the shaft
    (+Z) and PENNANT_FLY out (+X) to a point PENNANT_TIP of the way up the hoist, rippled a little; all of it
    team colour (its material and object carry team_colour = 1, as the plume's). Pennant space: the hoist's
    foot at the origin."""
    bm_ = bmesh.new()
    cols = 8
    columns = []
    for c in range(cols + 1):
        f = c / cols
        x = PENNANT_FLY * f
        y = PENNANT_RIPPLE * math.sin(x * 11.0 / PENNANT_SCALE)
        lo, hi = PENNANT_HOIST * PENNANT_TIP * f, PENNANT_HOIST * (1.0 - (1.0 - PENNANT_TIP) * f)
        columns.append((bm_.verts.new((x, y, lo)),) if c == cols else (bm_.verts.new((x, y, lo)), bm_.verts.new((x, y, hi))))
    for a, b in zip(columns, columns[1:]):
        bm_.faces.new((a[0], b[0], b[1], a[1]) if len(b) == 2 else (a[0], b[0], a[1]))
    cloth = material("Cataphract_Pennant_Team", (TEAM_BASE,) * 3)
    cloth["team_colour"] = 1.0                          # for the atlas's mask pass: this material is team colour
    obj = br.mesh_object("Cataphract_Pennant", bm_, cloth)
    obj["team_colour"] = 1.0
    return obj


# --------------------------------------------------------------------------- the long skirt

def _top_z(y):
    """The skirt's top line's height at y (SKIRT_TOP, linear between its points)."""
    pts = SKIRT_TOP
    if y <= pts[0][0]:
        return pts[0][1]
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return pts[-1][1]


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def _skin_weights(kd, mesh, names, point, n=4):
    """Bone weights at a point from the nearest skin vertices (inverse distance), the largest four, normalised."""
    w = {}
    for _co, idx, dist in kd.find_n(point, n):
        for g in mesh.data.vertices[idx].groups:
            w[names[g.group]] = w.get(names[g.group], 0.0) + g.weight / (dist + 1e-3)
    w = sorted(w.items(), key=lambda kv: -kv[1])[:4]
    total = sum(v for _b, v in w)
    return [(b, v / total) for b, v in w]


def cycle_fit(samples):
    """br_common.smooth_cycle over samples of any shape (n, ...): f(t, order) in the samples' shape, t in cycles."""
    arr = np.asarray(samples, dtype=float)
    fit = br.smooth_cycle(arr.reshape(len(arr), -1))
    return lambda t, order=0: np.asarray(fit(t, order)).reshape(arr.shape[1:])


def _dot(a, b):
    return np.einsum("...i,...i->...", a, b)


class Skirt:
    """The barding's long lamellar skirt, open at the back (the parting): SKIRT_PANELS flat rigid panels hung by
    their top edges from a line that runs round the flanks and the chest SKIRT_OFF off the horse's skin, their
    hems at SKIRT_HEM at rest. A panel's top edge rides the skin (the nearest skin vertices' bone weights); the
    panel swings about it by one angle, theta, outward from its hang as the body carries it: a damped pendulum
    (simulate: the Border Rider's slung spear, br_common.simulate_spear, hinged), pushed out by the skin (need:
    the horse's evaluated vertices, so the legs and the rest of it exactly).
    `show` sets the mesh for one frame. Positions are in the horse armature's space (the skirt is parented to it)."""

    def __init__(self, sc, hr):
        self.sc, self.hr = sc, hr
        mesh = sc.horse_mesh
        vco = [v.co.copy() for v in mesh.data.vertices]
        tree = BVHTree.FromPolygons(vco, [tuple(p.vertices) for p in mesh.data.polygons])
        kd = KDTree(len(vco))
        for i, co in enumerate(vco):
            kd.insert(co, i)
        kd.balance()
        names = {g.index: g.name for g in mesh.vertex_groups}
        self.dominant = [names[max(v.groups, key=lambda e: e.weight).group] if v.groups else "" for v in mesh.data.vertices]

        def ray(centre, n):
            hit = tree.ray_cast(centre + n * 1.5, -n)
            if hit[0] is None:
                raise RuntimeError(f"skirt: no skin at {tuple(centre)} along {tuple(n)}")
            return hit[0] + n * SKIRT_OFF, n
        # the top line: the left flank from the parting forward, the chest's arc, the right flank back
        flank = [ray(Vector((0.0, y, _top_z(y))), Vector((1.0, 0.0, 0.0))) for y in np.linspace(SKIRT_REAR, SKIRT_FRONT_Y, 60)]
        arc = [ray(Vector((0.0, SKIRT_FRONT_Y, _top_z(SKIRT_FRONT_Y))), Vector((math.cos(a), -math.sin(a), 0.0)))
               for a in np.radians(np.linspace(0.0, 180.0, 46))[1:-1]]
        right = [(Vector((-p.x, p.y, p.z)), Vector((-n.x, n.y, n.z))) for p, n in reversed(flank)]
        line = flank + arc + right
        pts = np.array([list(p) for p, _n in line])
        nrm = np.array([list(n) for _p, n in line])
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        nf, na = len(flank), len(arc)
        edges = [0.0, s[nf - 1], s[nf + na], s[-1]]

        def at(x):
            x = min(max(x, 0.0), s[-1])
            return Vector([float(np.interp(x, s, pts[:, c])) for c in range(3)])
        spans = [(edges[k] + (edges[k + 1] - edges[k]) * j / cnt, edges[k] + (edges[k + 1] - edges[k]) * (j + 1) / cnt)
                 for k, cnt in enumerate(SKIRT_PANELS) for j in range(cnt)]
        down = Vector((0.0, 0.0, -1.0))

        def frame(s0, s1, flare=0.0):
            """A panel's rest frame: its top corners, its hang turned `flare` rad out, normal and lengths."""
            ta, tb = at(s0 - SKIRT_OVERLAP), at(s1 + SKIRT_OVERLAP)
            n = Vector(nrm[(s >= s0 - 1e-9) & (s <= s1 + 1e-9)].mean(axis=0))
            n.z = 0.0
            n.normalize()
            h = (tb - ta).normalized()
            d = (down - h * down.dot(h)).normalized()
            out = (n - h * n.dot(h) - d * n.dot(d)).normalized()
            u0 = (d * (0.5 * (ta.z + tb.z) - SKIRT_HEM) + out * SKIRT_FLARE).normalized()
            side = 1.0 if h.cross(u0).dot(n) > 0 else -1.0
            n0 = h.cross(u0).normalized() * side
            u0, n0 = u0 * math.cos(flare) + n0 * math.sin(flare), n0 * math.cos(flare) - u0 * math.sin(flare)
            m0 = (ta + tb) * 0.5
            return {"ta": ta, "tb": tb, "m0": m0, "h0": h, "u0": u0, "n0": n0, "side": side, "flare": flare,
                    "la": (ta.z - SKIRT_HEM) / -u0.z, "lb": (tb.z - SKIRT_HEM) / -u0.z, "W": (tb - ta).length,
                    "w": [_skin_weights(kd, mesh, names, p) for p in (ta, tb, m0)]}
        # a panel that hangs over the skin at rest (the shoulders) flares out to clear it, up to SKIRT_FLARE_MAX
        self.panels = [frame(s0, s1) for s0, s1 in spans]
        self.bones = sorted({b for p in self.panels for w in p["w"] for b, _v in w})
        rest_skin = np.array([list(v) for v in vco])
        flares = np.clip(self.need(self.pose(hr), rest_skin), 0.0, math.radians(SKIRT_FLARE_MAX))
        self.panels = [frame(s0, s1, float(fl)) for (s0, s1), fl in zip(spans, flares)]
        verts, faces, bands = [], [], []
        for i, p in enumerate(self.panels):
            ta, tb, u0, n0, la, lb = p["ta"], p["tb"], p["u0"], p["n0"], p["la"], p["lb"]
            shift = n0 * (SKIRT_STAGGER if i % 2 else 0.0)
            corners = [ta + shift, tb + shift, tb + u0 * lb + shift, ta + u0 * la + shift]
            bm_ = bmesh.new()
            face = bm_.faces.new([bm_.verts.new(c) for c in corners])
            if face.normal.dot(n0) < 0:
                face.normal_flip()
            lo, hi = min(c.z for c in corners), max(c.z for c in corners)
            cuts, z = [SKIRT_HEM + SKIRT_EDGE], BARDING_HEM + BARDING_ROW * math.floor((lo - BARDING_HEM) / BARDING_ROW)
            while z < hi:
                cuts += [z, z + BARDING_LINE]
                z += BARDING_ROW
            for zc in sorted(set(round(c, 5) for c in cuts)):
                if lo + 1e-4 < zc < hi - 1e-4:
                    bmesh.ops.bisect_plane(bm_, geom=bm_.verts[:] + bm_.edges[:] + bm_.faces[:], dist=1e-6,
                                           plane_co=(0.0, 0.0, zc), plane_no=(0.0, 0.0, 1.0))
            bm_.verts.index_update()
            base = len(verts)
            verts += [list(v.co) for v in bm_.verts]
            for f in bm_.faces:
                faces.append(tuple(base + v.index for v in f.verts))
                zc = f.calc_center_median().z
                bands.append(2 if zc < SKIRT_HEM + SKIRT_EDGE else (0 if (zc - BARDING_HEM) % BARDING_ROW < BARDING_LINE else 1))
            p["block"] = (base, len(verts))
            bm_.free()
        self.rest = np.array(verts)
        self.bones = sorted({b for p in self.panels for w in p["w"] for b, _v in w})
        self.inertia = self.L ** 2 / 3.0                        # a plate about its top edge, per unit mass
        self.l_cm = self.L / 2.0
        self.k = self.inertia * (2 * math.pi * PANEL_HZ) ** 2
        self.c = 2 * PANEL_DAMPING * np.sqrt(self.k * self.inertia)
        # the mesh, every panel in one object
        me = bpy.data.meshes.new("Cataphract_Skirt_Mesh")
        me.from_pydata([tuple(v) for v in verts], [], faces)
        for k, rgb in enumerate(BARDING):
            me.materials.append(material(f"cat_barding_{k}", rgb))
        me.polygons.foreach_set("material_index", bands)
        me.update()
        self.obj = bpy.data.objects.new("Cataphract_Skirt", me)
        bpy.context.scene.collection.objects.link(self.obj)
        self.obj.parent = sc.horse
        self.obj.matrix_parent_inverse = Matrix.Identity(4)
        solid = self.obj.modifiers.new("thickness", "SOLIDIFY")
        solid.thickness, solid.offset = SKIRT_THICK, 0.0

    def pose(self, hp, down=(0.0, 0.0, -1.0)):
        """For horse pose hp (armature space), per panel: the hinge's middle M (P,3), its axis h, the hang as the
        body carries it u (square to h), the outward normal n; `down`."""
        skin = {b: np.array(hp[b] @ self.hr[b].inverted()) for b in self.bones}
        P = len(self.panels)
        M, h, u, n = (np.zeros((P, 3)) for _ in range(4))
        for i, p in enumerate(self.panels):
            Ta, Tb, Tm = (sum(w * skin[b] for b, w in ws) for ws in p["w"])
            a, b = (Ta @ np.array(list(p["ta"]) + [1.0]))[:3], (Tb @ np.array(list(p["tb"]) + [1.0]))[:3]
            M[i], h[i] = 0.5 * (a + b), (b - a) / np.linalg.norm(b - a)
            uu = Tm[:3, :3] @ np.array(p["u0"])
            uu -= h[i] * (uu @ h[i])
            u[i] = uu / np.linalg.norm(uu)
            nn = np.cross(h[i], u[i]) * p["side"]
            n[i] = nn / np.linalg.norm(nn)
        return {"M": M, "h": h, "u": u, "n": n, "down": np.array(down, dtype=float)}

    @property
    def L(self):
        return np.array([0.5 * (p["la"] + p["lb"]) for p in self.panels])

    @property
    def W(self):
        return np.array([p["W"] for p in self.panels])

    def need(self, fr, skin):
        """The angle (rad) each panel must swing out from its hang so the horse's skin (its evaluated vertices,
        armature space) within the panel's reach lies SKIN_CLEAR behind it: for a flat panel and a mesh, every
        vertex behind the plane keeps every face behind it. -inf where no skin can reach the panel."""
        rel = skin[None, :, :] - fr["M"][:, None, :]                                           # (P,V,3)
        a = np.einsum("pvi,pi->pv", rel, fr["h"])
        q = rel - a[..., None] * fr["h"][:, None, :]
        qu, qn = np.einsum("pvi,pi->pv", q, fr["u"]), np.einsum("pvi,pi->pv", q, fr["n"])
        rho = np.hypot(qu, qn)
        ok = (np.abs(a) <= self.W[:, None] / 2 + SKIN_CLEAR) & (qu > 0.0) & (rho < self.L[:, None] + SKIN_CLEAR)
        req = np.arctan2(qn, qu) + np.arcsin(np.clip(SKIN_CLEAR / np.maximum(rho, 1e-6), 0.0, 1.0))
        return np.where(ok, req, -np.inf).max(axis=1)

    def skin(self):
        """The horse's evaluated vertices now, in its armature's space."""
        co, _tr = hc.ac.world_mesh(self.sc.horse_mesh)
        M = np.array(self.sc.horse.matrix_world.inverted())
        return co @ M[:3, :3].T + M[:3, 3]

    def simulate(self, hps, skins, cycle_s, down=(0.0, 0.0, -1.0)):
        """The panels over a looping cycle of horse poses (a gait's samples, cycle_s long; `skins`: the horse's
        evaluated vertices at each, Skirt.skin): each a hinged damped pendulum (as br_common.simulate_spear)
        driven by the hinge's motion and gravity, pushed out by the skin (the legs), run PHYS_CYCLES times round so
        the loop closes. Returns the angles per sample (lists of P) and a report: the largest swing from the
        carried hang, the largest step between samples and the jump where the loop joins (deg)."""
        frames = [self.pose(hp, down) for hp in hps]
        n = len(frames)
        fit = {key: cycle_fit([f[key] for f in frames]) for key in ("M", "h", "u", "n")}
        needs = np.maximum(np.array([self.need(f, sk) for f, sk in zip(frames, skins)]), -10.0)   # (n, P)
        g = np.array(down, dtype=float) * 9.81
        steps = PHYS_STEPS
        dt = 1.0 / steps
        u, w = frames[0]["u"].copy(), np.zeros((len(self.panels), 3))
        out, swing, join = [None] * n, 0.0, []
        for cyc in range(PHYS_CYCLES):
            last = cyc == PHYS_CYCLES - 1
            for s in range(steps + (1 if last else 0)):
                t = s / steps
                h = _unit(fit["h"](t))
                ut = fit["u"](t)
                ut = _unit(ut - h * _dot(ut, h)[:, None])
                nt = fit["n"](t)
                nt = _unit(nt - h * _dot(nt, h)[:, None] - ut * _dot(nt, ut)[:, None])
                if last:
                    theta = np.arctan2(_dot(u, nt), _dot(u, ut))
                    if s < steps and s % (steps // n) == 0:
                        out[s // (steps // n)] = theta
                    if s in (0, steps):
                        join.append(theta)
                    swing = max(swing, float(np.degrees(np.abs(theta)).max()))
                    if s == steps:
                        break
                a_p = fit["M"](t, 2) / cycle_s ** 2
                w_ref = np.cross(ut, fit["u"](t, 1) / cycle_s)
                tau = (np.cross(u * self.l_cm[:, None], g[None, :] - a_p) + self.k[:, None] * np.cross(u, ut)
                       - self.c[:, None] * (w - w_ref))
                w = w + tau / self.inertia[:, None] * dt * cycle_s
                spin = _dot(w, h)
                w = h * spin[:, None]                                    # the hinge: it turns about its top edge only
                ang = spin * dt * cycle_s
                u = u * np.cos(ang)[:, None] + np.cross(h, u) * np.sin(ang)[:, None]
                u = _unit(u - h * _dot(u, h)[:, None])
                # the legs: swing out to clear them, losing the speed that drove inward
                theta = np.arctan2(_dot(u, nt), _dot(u, ut))
                x = t * n
                k0 = int(x) % n
                req = needs[k0] + (needs[(k0 + 1) % n] - needs[k0]) * (x - int(x))
                hit = theta < req
                if hit.any():
                    u[hit] = ut[hit] * np.cos(req[hit])[:, None] + nt[hit] * np.sin(req[hit])[:, None]
                    inward = _dot(w, h) * np.sign(_dot(np.cross(h, ut), nt)) < 0
                    w[hit & inward] = 0.0
        jump = float(np.degrees(np.abs(join[1] - join[0])).max())
        step = max(float(np.degrees(np.abs(b - a)).max()) for a, b in zip(out, out[1:] + out[:1]))
        return ([th.tolist() for th in out],
                {"swing_deg_max": round(swing, 1), "loop_join_deg": round(jump, 3), "step_deg_max": round(step, 1)})

    def hang(self, fr, skin):
        """Without a simulation: each panel at its hang (half as the body carries it, half plumb), out past the skin."""
        dn = fr["down"]
        plumb = dn[None, :] - fr["h"] * (fr["h"] @ dn)[:, None]
        plumb = _unit(_unit(plumb) * self.L[:, None] + fr["n"] * SKIRT_FLARE)
        theta = 0.5 * np.arctan2(_dot(plumb, fr["n"]), _dot(plumb, fr["u"]))
        return np.maximum(theta, self.need(fr, skin))

    def show(self, hp, theta=None, ground_z=None):
        """Set the mesh for horse pose hp: the panels at the simulated angles `theta` or, without them, hanging
        still (hang); none below the ground (world, if ground_z is given: such a panel swings the shorter way up)."""
        mw = self.sc.horse.matrix_world
        down = (mw.to_3x3().inverted() @ Vector((0.0, 0.0, -1.0))).normalized()
        fr = self.pose(hp, tuple(down))
        th = self.hang(fr, self.skin()) if theta is None else np.array(theta, dtype=float)
        M = np.array(mw)
        verts = np.zeros_like(self.rest)
        for i, p in enumerate(self.panels):
            a, b = p["block"]
            placed = self._place(fr, i, th[i], self.rest[a:b])
            if ground_z is not None and ((placed @ M[:3, :3].T + M[:3, 3])[:, 2] < ground_z + 0.01).any():
                for cand in sorted(np.radians(np.arange(-90.0, 91.0, 5.0)), key=abs):
                    trial = self._place(fr, i, th[i] + cand, self.rest[a:b])
                    if ((trial @ M[:3, :3].T + M[:3, 3])[:, 2] >= ground_z + 0.01).all():
                        th[i], placed = th[i] + cand, trial
                        break
            verts[a:b] = placed
        self.obj.data.vertices.foreach_set("co", verts.ravel())
        self.obj.data.update()
        return th

    def _place(self, fr, i, theta, pts):
        """Panel i's rest points at swing theta on the frame fr."""
        p = self.panels[i]
        h, ut, nt = fr["h"][i], fr["u"][i], fr["n"][i]
        u = ut * math.cos(theta) + nt * math.sin(theta)
        nn = np.cross(h, u) * p["side"]
        A = np.array([h, u, nn / np.linalg.norm(nn)])                         # rows: the axes now
        A0 = np.array([list(p["h0"]), list(p["u0"]), list(p["n0"])])        # rows: the rest axes
        return fr["M"][i] + ((pts - np.array(p["m0"])) @ A0.T) @ A

    def leg_tree(self):
        """The horse's bare legs (its evaluated triangles whose corners the leg bones lead, the thighs left out:
        the shell covers those) and the rest of it, as two BVH trees (the whole horse twice if the evaluated
        mesh's vertices do not match the mesh's)."""
        co, tr = hc.ac.world_mesh(self.sc.horse_mesh)
        if len(co) != len(self.dominant):
            t = BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)
            return t, t
        leg = np.array([("Leg" in g and not g.startswith("BackLeg.")) or g.startswith(("FF", "IK")) for g in self.dominant])
        is_leg = leg[tr].all(axis=1)
        return tuple(BVHTree.FromPolygons(co.tolist(), tr[sel].tolist(), all_triangles=True) for sel in (is_leg, ~is_leg))


# --------------------------------------------------------------------------- the helmet and its plume

def _srgb(c):
    return 1.055 * c ** (1 / 2.4) - 0.055 if c > 0.0031308 else 12.92 * c


def _linear(c):
    return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92


def team_tint(team=TEAM_SAMPLE, base=TEAM_BASE, strength=TEAM_MASK_STRENGTH):
    """The plume's colour in game (linear, for the review renders): the in-game shader multiplies the sprite's
    pixels by (1 - m) + m x team, m = strength where the mask is full (preview_hoplite_team_colour.py)."""
    return tuple(_linear(_srgb(base) * ((1.0 - strength) + strength * t)) for t in team)


def build_helmet(head_rest):
    """The helmet: sheffrator's (b3/gear/cat_helmet.py; no .blend holding it may be saved: strip_models()), fitted to
    the rider's head in its rest pose by HELMET, its aventail lengthened round the back and flared. Returns the object
    (the caller parents it to the Head bone), the plume's socket, the finial's top (the rider's rest pose), and the
    matrix taking the rest pose to the helmet's own upright frame (for the plume's collider)."""
    h = HELMET
    me = cat_helmet.helmet_mesh().copy()                  # the loaded model stays in its own frame
    me.name = "Cataphract_Helmet_Mesh"
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    piece = np.zeros(len(me.polygons), dtype=int)
    me.attributes["piece"].data.foreach_get("value", piece)
    aventail = np.zeros(len(me.vertices), dtype=bool)
    k_av = cat_helmet.info()["mesh"]["pieces"].index("Aventail_Low")
    for p in me.polygons:
        if piece[p.index] == k_av:
            aventail[list(p.vertices)] = True
    axis = np.array(h["axis"])
    rad = co[:, :2] - axis
    uy = rad[:, 1] / np.maximum(np.linalg.norm(rad, axis=1), 1e-9)
    t = np.clip((uy + 0.3) / 0.8, 0.0, 1.0)
    back = t * t * (3.0 - 2.0 * t) * aventail                  # 0 at the front, 1 round the back
    below = np.clip(h["rim"] - co[:, 2], 0.0, None)
    co[:, 2] = np.where(co[:, 2] < h["rim"], h["rim"] - below * (1.0 + h["stretch"] * back), co[:, 2])
    depth = np.clip((h["rim"] - co[:, 2]) / (h["rim"] - h["hem"]), 0.0, None) * aventail
    co[:, :2] = axis + rad * (1.0 + h["flare"] * depth)[:, None]
    me.vertices.foreach_set("co", co.reshape(-1))
    me.update()
    up = head_rest.to_3x3().col[1].normalized()                 # the Head bone's own axis, up the head
    placed = (Matrix.Translation(Vector(h["at"]) + Vector(h["offset"])) @ Vector((0.0, 0.0, 1.0)).rotation_difference(up)
              .to_matrix().to_4x4() @ Matrix.Rotation(math.radians(h["tilt"]), 4, "X"))
    fit = placed @ Matrix.Scale(h["scale"], 4) @ Matrix.Translation(-Vector(h["eye"]))
    me.transform(fit)
    obj = bpy.data.objects.new("Cataphract_Helmet", me)
    bpy.context.scene.collection.objects.link(obj)
    return obj, fit @ Vector(cat_helmet.socket()), placed.inverted()


def strip_models():
    """Before saving any .blend (the builders here save none): the downloaded models leave bpy.data, the helmet
    (cat_helmet) first, then the mace (cat_gear, which puts its old procedural mace back)."""
    cat_helmet.strip_models()
    cat_gear.strip_models()


def _swing(pivot, target, L, hz, cycle_s, n, down, clear=None):
    """One length of the plume over a looping cycle: a damped spherical pendulum (br_common.simulate_spear's
    equation) hanging from `pivot`(t) toward `target`(t) (cycle fits), run PHYS_CYCLES times round. `clear(t, u)`
    may push it out of the helmet. Returns its direction per sample, per step of the last cycle, the largest
    swing from the target and the jump where the loop joins (deg)."""
    inertia, l_cm = L * L / 3.0, L / 2.0
    k = inertia * (2 * math.pi * hz) ** 2
    c = 2 * PLUME_DAMPING * math.sqrt((k + l_cm * 9.81) * inertia)
    g = np.array(down, dtype=float) * 9.81
    steps, dt = PHYS_STEPS, 1.0 / PHYS_STEPS
    u, w = _unit(target(0.0)), np.zeros(3)
    out, per_step, swing, join = [None] * n, [], 0.0, []
    for cyc in range(PHYS_CYCLES):
        last = cyc == PHYS_CYCLES - 1
        for s in range(steps + (1 if last else 0)):
            t = s / steps
            ut = _unit(target(t))
            if last:
                if s < steps:
                    per_step.append(u.copy())
                    if s % (steps // n) == 0:
                        out[s // (steps // n)] = u.copy()
                if s in (0, steps):
                    join.append(u.copy())
                swing = max(swing, math.degrees(math.acos(min(1.0, max(-1.0, float(u @ ut))))))
                if s == steps:
                    break
            h = dt * cycle_s
            a_p = pivot(t, 2) / cycle_s ** 2
            w_ref = np.cross(ut, target(t, 1) / cycle_s)
            tau = np.cross(u * l_cm, g - a_p) + k * np.cross(u, ut) - c * (w - w_ref)
            w = w + tau / inertia * h
            w -= u * (w @ u)
            ang = np.linalg.norm(w) * h
            if ang > 1e-12:
                ax = w / np.linalg.norm(w)
                u = u * math.cos(ang) + np.cross(ax, u) * math.sin(ang) + ax * (ax @ u) * (1.0 - math.cos(ang))
                u /= np.linalg.norm(u)
            if clear is not None:
                u = clear(t, u)
    jump = math.degrees(math.acos(min(1.0, max(-1.0, float(join[0] @ join[1])))))
    return out, per_step, swing, jump


class Plume:
    """The horse-hair plume from the helmet's finial, in the team colour: two lengths of hair, each a damped
    spherical pendulum (br_common.simulate_spear's equation) hanging from the end of the one above, its hang partly
    carried by the head (PLUME_BODY), the rest plumb; looser than the barding's panels. One tuft, spreading out.
    `simulate` over a looping cycle of head poses; `show` builds the mesh for one frame (the rider's armature
    space: the object is parented to the review turntable, like the reins)."""

    def __init__(self, sc, head_rest, socket, helmet, upright=None):
        """`upright` (4x4) takes the rest pose to a frame where the helmet stands upright (its axis along z); the
        helmet's solid is a solid of revolution about that axis."""
        self.sc = sc
        self.upright = np.array(upright if upright is not None else Matrix.Identity(4))
        co, _tr = hc.ac.world_mesh(helmet)                                     # the head's solid, from the helmet
        co = co @ self.upright[:3, :3].T + self.upright[:3, 3]
        top = float(self.upright[2, :3] @ np.array(socket) + self.upright[2, 3])
        bowl = co[(co[:, 2] > top - 0.20) & (co[:, 2] < top - 0.05)]
        self.axis = 0.5 * (bowl[:, :2].min(axis=0) + bowl[:, :2].max(axis=0))  # the bowl's centre (x, y), upright
        radial = np.hypot(co[:, 0] - self.axis[0], co[:, 1] - self.axis[1])
        heights = np.arange(co[:, 2].min(), co[:, 2].max() + 0.01, 0.01)
        radii = [radial[np.abs(co[:, 2] - z) <= 0.01].max() if (np.abs(co[:, 2] - z) <= 0.01).any() else 0.0 for z in heights]
        self.profile = (heights, np.array(radii) + HEAD_CLEAR)
        inv = head_rest.inverted()
        self.root_local = inv @ socket
        self.root = np.array(socket)                                           # show() keeps it up to date
        self.rest_local = [inv.to_3x3() @ Vector(d).normalized() for d in PLUME_REST]
        self.drop = [-Vector(d).normalized().z for d in PLUME_REST]            # each length's plumb share of its hang
        self.head_rest = head_rest.copy()
        self.L = PLUME_LINKS
        self.mat = material("Cataphract_Plume_Team", (TEAM_BASE,) * 3)
        self.mat["team_colour"] = 1.0                       # for the atlas's mask pass: this material is team colour
        self.obj = br.mesh_object("Cataphract_Plume", bmesh.new(), self.mat)
        self.obj["team_colour"] = 1.0
        self.obj.parent = sc.tt
        self.tint(TEAM_SAMPLE)

    def tint(self, team):
        """Show the plume in a team's colour as the game would (team_tint), or neutral (team None: the atlas's
        colour pass, whose team mask then carries the colour)."""
        rgb = team_tint(team) if team is not None else (TEAM_BASE,) * 3
        self.mat.diffuse_color = tuple(rgb) + (1.0,)

    def pose(self, head, down=(0.0, 0.0, -1.0)):
        """For the Head bone's matrix (the rider's armature space): the root, the lengths' hangs (2,3) and the
        head's motion from its rest pose (4,4), which carries the helmet's solid (self.profile)."""
        r3 = head.to_3x3()
        dn = Vector(down)
        hangs = []
        for d, share, drop in zip(self.rest_local, PLUME_BODY, self.drop):
            carried = (r3 @ d).normalized()
            horiz = carried - dn * carried.dot(dn)
            horiz = horiz.normalized() if horiz.length > 1e-6 else Vector((0.0, 1.0, 0.0))
            plumb = horiz * math.sqrt(max(0.0, 1.0 - drop * drop)) + dn * drop
            hangs.append(list((carried * share + plumb * (1.0 - share)).normalized()))
        return np.array(head @ self.root_local), np.array(hangs), np.array(head @ self.head_rest.inverted())

    def _out_of(self, p, end, motion):
        """The direction from p toward `end` turned so the length (points along it) stays out of the helmet's
        solid (carried by `motion`, 4x4), each inside point pushed out radially from the axis; None if clear."""
        inv = self.upright @ np.linalg.inv(motion)                             # to the rest pose, the helmet upright
        back = np.linalg.inv(inv)
        L = np.linalg.norm(end - p)
        u = (end - p) / L
        moved = False
        for _ in range(3):
            worst = None
            for f in (0.35, 0.7, 1.0):
                e = inv[:3, :3] @ (p + u * L * f) + inv[:3, 3]
                allowed = float(np.interp(e[2], *self.profile, left=0.0, right=0.0))
                d = e[:2] - self.axis
                dist = float(np.linalg.norm(d))
                if dist < allowed:
                    d = d / dist if dist > 1e-6 else np.array([0.0, 1.0])
                    q = np.array([self.axis[0] + d[0] * allowed, self.axis[1] + d[1] * allowed, e[2]])
                    cand = _unit(back[:3, :3] @ q + back[:3, 3] - p)
                    if worst is None or cand @ u < worst @ u:
                        worst = cand
            if worst is None:
                break
            u, moved = worst, True
        return u if moved else None

    def _clear(self, root, u, motion):
        """Keep each length's end out of the head's solid (the end pushed out, the length kept)."""
        p, u = root, u.copy()
        for i, L in enumerate(self.L):
            moved = self._out_of(p, p + u[i] * L, motion)
            if moved is not None:
                u[i] = moved
            p = p + u[i] * L
        return u

    def simulate(self, heads, cycle_s, down=(0.0, 0.0, -1.0)):
        """The plume over a looping cycle of Head matrices, the upper length first (hanging from the socket), then
        the lower (from the upper's end). Returns per sample the lengths' directions ((2,3) lists) and a report:
        the largest swing from the hang, the largest step between samples and the jump where the loop joins (deg)."""
        frames = [self.pose(hd, down) for hd in heads]
        n = len(frames)
        root, hang, motion = (cycle_fit([f[i] for f in frames]) for i in range(3))
        L1, L2 = self.L

        def clear1(t, u):
            moved = self._out_of(root(t), root(t) + u * L1, motion(t))
            return u if moved is None else moved
        up1, steps1, sw1, j1 = _swing(root, lambda t, o=0: hang(t, o)[0], L1, PLUME_HZ[0], cycle_s, n, down, clear1)
        end = cycle_fit([root(s / PHYS_STEPS) + u * L1 for s, u in enumerate(steps1)])

        def clear2(t, u):
            moved = self._out_of(end(t), end(t) + u * L2, motion(t))
            return u if moved is None else moved
        up2, _s2, sw2, j2 = _swing(end, lambda t, o=0: hang(t, o)[1], L2, PLUME_HZ[1], cycle_s, n, down, clear2)
        out = [[list(a), list(b)] for a, b in zip(up1, up2)]
        step = max(math.degrees(math.acos(min(1.0, max(-1.0, float(np.array(a[i]) @ np.array(b[i]))))))
                   for a, b in zip(out, out[1:] + out[:1]) for i in range(2))
        return out, {"swing_deg_max": round(max(sw1, sw2), 1), "loop_join_deg": round(max(j1, j2), 3),
                     "step_deg_max": round(step, 1)}

    def show(self, head, dirs=None, down=(0.0, 0.0, -1.0)):
        """Build the plume for the Head matrix: its lengths along `dirs` (simulated) or hanging still. The hair is
        one tuft, gathered at the socket and spreading sideways toward its end (PLUME_SPREAD: its half width and
        half depth at the root, the joint and the end)."""
        root, hangs, motion = self.pose(head, down)
        u = self._clear(root, _unit(np.array(dirs if dirs is not None else hangs, dtype=float)), motion)
        up = np.array(head.to_3x3().col[1])
        up /= np.linalg.norm(up)
        L1, L2 = self.L
        joint = root + u[0] * L1
        pts = [root, root + u[0] * L1 * 0.5, joint, joint + u[1] * L2 * 0.5, joint + u[1] * L2]
        size = np.array(PLUME_SPREAD)
        sizes = [size[0], 0.5 * (size[0] + size[1]), size[1], 0.5 * (size[1] + size[2]), size[2]]
        bm_ = bmesh.new()
        rings = []
        for j, q in enumerate(pts):
            along = _unit(pts[min(j + 1, 4)] - pts[max(j - 1, 0)])
            side = np.cross(along, up)
            side = _unit(side) if np.linalg.norm(side) > 1e-6 else np.array([1.0, 0.0, 0.0])
            depth = _unit(np.cross(side, along))
            rw, rd = sizes[j]
            rings.append([bm_.verts.new(tuple(q + side * rw * math.cos(a) + depth * rd * math.sin(a)))
                          for a in np.linspace(0.0, 2 * math.pi, 10, endpoint=False)])
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(10):
                bm_.faces.new((r0[k], r0[(k + 1) % 10], r1[(k + 1) % 10], r1[k]))
        for ring, q in ((rings[0], pts[0]), (rings[-1], pts[-1])):
            c = bm_.verts.new(tuple(q))
            for k in range(10):
                bm_.faces.new((ring[k], ring[(k + 1) % 10], c))
        bm_.normal_update()
        br.replace_mesh(self.obj, bm_)
        self.root = root
        return u

    def root_world(self):
        """The plume's root in the finial, as show() last built it (world)."""
        return np.array(self.obj.matrix_world @ Vector(self.root.tolist()))


# --------------------------------------------------------------------------- the stage

class Stage:
    """The scene (the outfit, the horse, the Border Rider's seat), the kit, and the carry poses."""

    def __init__(self):
        self.sc, self.rider, self.hr, self.torso_rest, self.back_z, self.s0, _c = bm.setup()
        sc = self.sc
        saved = json.loads((ART / "border_rider" / "data" / "mounted.json").read_text(encoding="utf-8"))
        bm.load_calibration(self.rider, saved["calibration"])
        self.digits = {**self.rider.digits, **{n: q.to_matrix().to_4x4() for n, q in sc.grip["r"]["digits"].items()}}
        self.sock_l, self.sock_r = sc.grip["l"]["socket"], sc.grip["r"]["socket"]
        bm.apply_rider(sc, br.Pose(sc.rig).fk({}))
        self.tack = br.build_tack(self.back_z)
        br.parent_keep(self.tack, sc.horse, "Torso2")
        self.barding = build_barding(sc, self.back_z)
        self.skirt = Skirt(sc, self.hr)
        self.mace, self.lance, self.pennant = build_mace(), build_lance(), build_pennant()
        self.reins = br.mesh_object("Cataphract_Reins", bmesh.new(), br.material("br_strap", "strap"))
        for o in (self.mace, self.lance, self.pennant, self.reins):
            o.parent = sc.tt
        head_rest = self.hr["Head"]
        self.bit = {s: head_rest.inverted() @ (head_rest @ Vector((0.0, 0.85 * sc.horse.data.bones["Head"].length, 0.0))
                                               + Vector((s * 0.05, 0.0, -0.04))) for s in (1, -1)}
        self.calib = {}
        # the helmet (sheffrator's; Sol's is hidden by br.HIDE) and its plume: own props on the rider's Head bone
        rider_head = sc.rig.matrix_world @ sc.rig.data.bones["Head"].matrix_local
        self.helmet, socket, upright = build_helmet(rider_head)
        br.parent_keep(self.helmet, sc.rig, "Head")
        coif = material("Cataphract_Coif", COIF)            # the head under the helmet, seen only through the mask's
        for o in self.sc.body:                              # eye slits: a dark padded coif (an object-level material;
            if o.name in HEAD_PARTS:                        # Sol's outfit is unchanged)
                for slot in o.material_slots:
                    slot.link, slot.material = "OBJECT", coif
        self.plume = Plume(sc, rider_head, socket, self.helmet, upright)
        self.team_colour(TEAM_SAMPLE)                       # the reviews show the team cloth in the sample colour
        self.body = list(sc.body) + [self.helmet]
        print("## metal sheen (metallic, roughness)", metal_sheen())
        self._phys = {}

    # the targets, in the saddle frame S
    def weapon(self, S, fam, roll, point=None, direction=None):
        """The family's weapon (butt at the origin, +Z along it) held at `point` along `direction` (the carry
        pose by default), the fist turned `roll` deg about the shaft."""
        rs = S.to_3x3()
        p0 = CARRY[fam][0]
        d0 = Vector(self.calib[fam]["direction"]) if fam in self.calib else CARRY[fam][1][0]
        p = S @ (p0 if point is None else point)
        d = rs @ (d0 if direction is None else direction)
        grip = MACE_GRIP if fam == "A" else LANCE_GRIP
        return frame_z(p, d, roll, rs @ Vector((0.0, -1.0, 0.0))) @ Matrix.Translation((0.0, 0.0, -grip))

    def weapon_hand(self, weapon_m, fam):
        grip = MACE_GRIP if fam == "A" else LANCE_GRIP
        return weapon_m @ Matrix.Translation((0.0, 0.0, grip)) @ self.sock_r.inverted()

    @staticmethod
    def grip_frame(fam, weapon_m):
        """The weapon's frame at the fist (+Z along the shaft): what a state blends between keys."""
        return weapon_m @ Matrix.Translation((0.0, 0.0, MACE_GRIP if fam == "A" else LANCE_GRIP))

    @staticmethod
    def from_grip(fam, grip_m):
        return grip_m @ Matrix.Translation((0.0, 0.0, -(MACE_GRIP if fam == "A" else LANCE_GRIP)))

    def solve_grip(self, S, pose, fam, point, directions, rolls, swivels=None):
        """The weapon held with the fist at `point` (saddle frame S) by a body `pose`: each direction and turn
        in the fist with its best elbow swivel, best first: (short, wrist_deg, direction, roll, swivel)."""
        rs, out = S.to_3x3(), []
        for d in directions:
            for r in rolls:
                hand = self.weapon_hand(self.weapon(S, fam, r, point=point, direction=d), fam)
                res = []
                for sw in (SWIVELS if swivels is None else swivels):
                    rep = self.rider._arm(pose.clone(), "r", hand, rs, sw)
                    res.append((rep["short_mm"] > 1.0, rep["wrist_deg"], sw))
                best = min(res)
                out.append((best[0], best[1], tuple(d), r, best[2]))
        out.sort()
        return out

    def hold(self, S, fam, grip_m, swivel, lean=None, twist=0.0, look=(0.0, None)):
        """The seated pose on S with the reins in the left fist and the right fist on the weapon's grip frame
        `grip_m` (world), the right elbow at `swivel`: (pose, report, weapon matrix)."""
        rider, c = self.rider, self.calib
        pose, rep = rider.body(S, lean=lean, twist=twist, look=look, digits=self.digits)
        rs = S.to_3x3()
        rep["arm_l"] = rider._arm(pose, "l", self.rein_hand(S, c["reins"]["roll"]), rs, c["reins"]["swivel"])
        w = self.from_grip(fam, grip_m)
        rep["arm_r"] = rider._arm(pose, "r", self.weapon_hand(w, fam), rs, swivel)
        return pose, rep, w

    # the horse posed by blending two source frames' bone transforms
    def horse_pose(self, action, frame):
        """The horse at `frame` of `action` from its rest pose (bones the action leaves out stay at rest)."""
        for pb in self.sc.horse.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        return self.sc.horse_pose(action, frame)

    def horse_basis(self, action, frame):
        self.horse_pose(action, frame)
        return {pb.name: pb.matrix_basis.copy() for pb in self.sc.horse.pose.bones}

    def set_horse(self, basis):
        horse = self.sc.horse
        horse.animation_data.action = None
        for pb in horse.pose.bones:
            pb.matrix_basis = basis[pb.name]
        bpy.context.view_layer.update()
        return {pb.name: pb.matrix.copy() for pb in horse.pose.bones}

    def rein_hand(self, S, roll, axis=None):
        rs = S.to_3x3()
        p = REIN_FIST[0]
        z = Vector(self.calib["reins"]["axis"]) if axis is None else axis
        return frame_z(S @ p, rs @ z, roll, rs @ Vector((1.0, 0.0, 0.0))) @ self.sock_l.inverted()

    def follow(self, S, absorb):
        """The chest's bounce (absorb, radians) carried to the fists: a turn about the seat."""
        if not absorb:
            return Matrix.Identity(4)
        pivot = S @ self.rider.pelvis
        turn = Quaternion(S.to_3x3().col[0].normalized(), HANDS_FOLLOW * absorb).to_matrix().to_4x4()
        return Matrix.Translation(pivot) @ turn @ Matrix.Translation(-pivot)

    def pennant_frame(self, lance_m, S, swing=0.0):
        """The pennant at the lance's head, flying back (the saddle frame's +Y) square to the shaft, swung
        `swing` deg about the shaft."""
        a = lance_m.to_3x3().col[2].normalized()
        p = lance_m @ Vector((0.0, 0.0, LANCE_LEN - PENNANT_AT))
        out = S.to_3x3() @ Vector((0.0, 1.0, 0.0))
        out = Quaternion(a, math.radians(swing)) @ (out - a * out.dot(a)).normalized()
        return Matrix.Translation(p) @ Matrix((out, a.cross(out), a)).transposed().to_4x4()

    def load_calibration(self):
        """The calibration item 1 stored (data/ride.json): every state carries the same way."""
        self.calib = json.loads((DATA / "ride.json").read_text(encoding="utf-8"))["calibration"]
        return self.calib

    def calibrate(self, probes):
        """Once for every state that carries: the rein fist's turn and the weapon fist's turn about the
        shaft (per family), and each arm's elbow swivel, for the straightest wrist over the probe saddles
        (the horse at rest and samples of its gaits)."""
        rider, out = self.rider, {}
        bodies = [(S, th, rider.body(S, absorb=th, digits=self.digits)[0]) for S, th in probes]

        def worst(side, target):
            res = []
            for sw in SWIVELS:
                reps = [rider._arm(pose.clone(), side, self.follow(S, th) @ target(S), S.to_3x3(), sw)
                        for S, th, pose in bodies]
                res.append((max(r["short_mm"] for r in reps) > 1.0, max(r["wrist_deg"] for r in reps), sw))
            return min(res)

        best = min(worst("l", lambda S, r=r, a=a: self.rein_hand(S, r, a)) + (r, i)
                   for i, a in enumerate(REIN_FIST[1]) for r in ROLLS)
        out["reins"] = {"axis": tuple(round(v, 4) for v in REIN_FIST[1][best[4]]), "roll": best[3], "swivel": best[2],
                        "wrist_deg": round(best[1], 2), "short": best[0]}
        self.calib = out
        ths = [th for _S, th in probes]
        absorbs = (0.0, min(ths), max(ths))
        swinging = self._gait_skirts()
        for fam in "AB":
            rows = []
            for i, d in enumerate(CARRY[fam][1]):          # each direction's best turn and swivel, then its crossings
                short, wrist, sw, r = min(worst("r", lambda S, r=r, d=d, fam=fam: self.weapon_hand(
                    self.weapon(S, fam, r, direction=d), fam)) + (r,) for r in ROLLS)
                out[fam] = {"direction": tuple(round(v, 4) for v in d), "roll": r, "swivel": sw,
                            "wrist_deg": round(wrist, 2), "short": short}
                hits = self.weapon_hits(fam, absorbs) + self.weapon_skirt_hits(fam, swinging)
                rows.append((short, hits, wrist, i, dict(out[fam])))
            rows.sort(key=lambda t: t[:4])
            out[fam] = {**rows[0][4], "crossings": rows[0][1]}
        self.sc.horse_rest()
        print("## calibration", out)
        return out

    def _gait_skirts(self):
        """The skirt swinging through both gaits' loops (gait_physics): per sample the saddle frame, the chest's
        bounce and a BVH tree of the panels there, for weapon_skirt_hits."""
        out = []
        for action in GAIT_ACTIONS:
            phys = self.gait_physics(action)
            hps = [self.horse_pose(action, k) for k in range(GAIT_SAMPLES)]
            saddles = [br.saddle_frame(hp, self.s0, self.torso_rest) for hp in hps]
            absorb = br.absorb_pitch(saddles)
            for k, hp in enumerate(hps):
                self.horse_pose(action, k)
                self.skirt.show(hp, phys["skirt"][k])
                bpy.context.view_layer.update()
                out.append((saddles[k], absorb[k], tree_of([self.skirt.obj])))
        self.sc.horse_rest()
        return out

    def weapon_skirt_hits(self, fam, swinging):
        """Triangle pairs where the weapon, carried as the calibration now stands, crosses the barding's panels as
        they swing through the gaits (the weapon's own mesh placed per sample; the skirt as _gait_skirts left it)."""
        obj = self.mace if fam == "A" else self.lance
        me = obj.data
        co = np.array([list(v.co) for v in me.vertices])
        tris = [(p.vertices[0], p.vertices[i], p.vertices[i + 1]) for p in me.polygons for i in range(1, len(p.vertices) - 1)]
        n = 0
        for S, th, tree in swinging:
            w = np.array(self.follow(S, th) @ self.weapon(S, fam, self.calib[fam]["roll"]))
            placed = co @ w[:3, :3].T + w[:3, 3]
            n += len(BVHTree.FromPolygons(placed.tolist(), tris, all_triangles=True).overlap(tree))
        return n

    def weapon_hits(self, fam, absorbs=(0.0,)):
        """Triangle pairs where the carried weapon crosses the horse or its barding (at rest) or the rider
        (the fist left out; the chest at rest and at each bounce in `absorbs`)."""
        sc = self.sc
        hr = sc.horse_rest()
        obj = self.mace if fam == "A" else self.lance
        n = 0
        for k, th in enumerate(absorbs):
            pose, _rep, w = self.carry(self.s0, th, fam)
            bm.apply_rider(sc, pose)
            self.skirt.show(hr)
            obj.matrix_basis = w
            bpy.context.view_layer.update()
            grip = (pose.m["hand_r"] @ self.sock_r).translation
            n += crossings([obj], bm.tree_away(self.body, grip, 0.12))
            if k == 0:
                n += crossings([obj], tree_of([sc.horse_mesh] + self.barding_objects()))
        return n

    def carry(self, S, absorb, fam, lean=None, look=(0.0, None)):
        """The mounted carry pose on saddle frame S: the pose, its report and the props' matrices."""
        rider, c = self.rider, self.calib
        pose, rep = rider.body(S, lean=lean, look=look, absorb=absorb, digits=self.digits)
        rs, ride = S.to_3x3(), self.follow(S, absorb)
        left = ride @ self.rein_hand(S, c["reins"]["roll"])
        rep["arm_l"] = rider._arm(pose, "l", left, rs, c["reins"]["swivel"])
        w = ride @ self.weapon(S, fam, c[fam]["roll"])
        rep["arm_r"] = rider._arm(pose, "r", self.weapon_hand(w, fam), rs, c[fam]["swivel"])
        return pose, rep, w

    def props(self, pose, hp, S, fam, weapon_m, rear=None, swing=0.0):
        """The weapon where the fist holds it, the pennant, and the reins from the bit to the left fist."""
        rear = Matrix.Identity(4) if rear is None else rear
        grip = MACE_GRIP if fam == "A" else LANCE_GRIP
        w = pose.m["hand_r"] @ self.sock_r @ Matrix.Translation((0.0, 0.0, -grip)) if weapon_m is None else weapon_m
        fist = pose.m["hand_l"] @ self.sock_l
        reins = br.rein_path(rear @ hp["Head"] @ self.bit[1], rear @ hp["Head"] @ self.bit[-1], fist.translation, fist)
        return {"weapon": w, "pennant": self.pennant_frame(w, S, swing) if fam == "B" else None, "reins": reins,
                "fam": fam}

    def gait_physics(self, action):
        """The barding's panels and the plume swinging over a gait's loop (its 32 samples, 0.8 s), cached:
        {"skirt": angles per sample, "plume": directions per sample, "report": both simulations' reports}.
        The plume rides the head as the seat carries it (the same in both families)."""
        if action not in self._phys:
            sc = self.sc
            hps, skins = [], []
            for k in range(GAIT_SAMPLES):
                hps.append(self.horse_pose(action, k))
                skins.append(self.skirt.skin())
            saddles = [br.saddle_frame(hp, self.s0, self.torso_rest) for hp in hps]
            absorb = br.absorb_pitch(saddles)
            heads = [self.rider.body(S, absorb=th, digits=self.digits)[0].m["Head"].copy() for S, th in zip(saddles, absorb)]
            skirt, rs = self.skirt.simulate(hps, skins, br.CYCLE_S)
            plume, rp = self.plume.simulate(heads, br.CYCLE_S)
            self._phys[action] = {"skirt": skirt, "plume": plume, "report": {"skirt": rs, "plume": rp}}
        return self._phys[action]

    def show(self, action, frame, pose, props, rear=None):
        """Pose the scene: the horse at `frame` of `action` (or, with action None, `frame` = its bones' basis),
        the rider, the weapon, the pennant, the reins, the barding's skirt and the helmet's plume. The skirt and
        the plume take props["skirt"] / props["plume"] (simulated: Skirt.simulate, Plume.simulate); at a gait's
        own samples (GAIT_ACTIONS, frame 0-31) the cached gait_physics; otherwise they hang still, the skirt
        clear of the legs and the ground."""
        sc = self.sc
        if action is None:
            self.set_horse(frame)
        else:
            self.horse_pose(action, frame)
        if rear is not None:
            sc.horse_tt.matrix_basis = rear
        bm.apply_rider(sc, pose)
        skirt, plume = props.get("skirt"), props.get("plume")
        if (skirt is None or plume is None) and action in GAIT_ACTIONS and float(frame).is_integer() \
                and 0 <= int(frame) < GAIT_SAMPLES:
            phys = self.gait_physics(action)
            self.horse_pose(action, frame)                      # (the simulation posed the horse through its loop)
            skirt = phys["skirt"][int(frame)] if skirt is None else skirt
            plume = phys["plume"][int(frame)] if plume is None else plume
        self.skirt.show({pb.name: pb.matrix.copy() for pb in sc.horse.pose.bones}, skirt, hc.GROUND_Z)
        self.plume.show(pose.m["Head"], plume)
        fam = props["fam"]
        self.mace.hide_render = fam != "A"
        self.lance.hide_render = self.pennant.hide_render = fam != "B"
        (self.mace if fam == "A" else self.lance).matrix_basis = props["weapon"]
        if fam == "B" and props["pennant"] is not None:
            self.pennant.matrix_basis = props["pennant"]
        self.reins.hide_render = props["reins"] is None
        if props["reins"] is not None:
            bm.set_reins(self.reins, props["reins"])
        bpy.context.view_layer.update()

    def objects(self):
        return ([self.sc.horse_mesh, self.barding, self.skirt.obj, self.tack, self.mace, self.lance, self.pennant, self.reins,
                 self.plume.obj] + self.body)

    def barding_objects(self):
        """The barding: its shell and its skirt (for crossing checks)."""
        return [self.barding, self.skirt.obj]

    def helmet_crossings(self, weapon=None):
        """Triangle pairs, as the scene stands: the helmet with the weapon, the arms (the hands), the head under it
        and the torso's armour (the aventail pressing on it); the plume with the rider, the helmet and the weapon
        (the finial's surface within 3 cm of the plume's root, where it is seated, left out)."""
        helmet_t = tree_of([self.helmet])
        named = lambda names: [o for o in self.body if o.name in names]  # noqa: E731
        others = self.body + ([weapon] if weapon is not None else [])
        return {"weapon_helmet": crossings([weapon], helmet_t) if weapon is not None else 0,
                "hands_helmet": crossings(named(("Male_Peasant_Arms",)), helmet_t),
                "head_helmet": crossings(named(HEAD_PARTS), helmet_t),
                "helmet_torso": crossings([self.helmet], tree_of(named(TORSO_PARTS))),
                "plume_rider_weapon": crossings([self.plume.obj], bm.tree_away(others, self.plume.root_world(), 0.03))}

    def team_objects(self):
        """What the atlas's mask pass must mark as team colour (they and their materials carry team_colour = 1):
        the plume and the pennant. Render them with team_colour(None) for the atlas's colour pass."""
        return [self.plume.obj, self.pennant]

    def team_colour(self, team=TEAM_SAMPLE):
        """The team-colour cloth (the plume, the pennant) in a team's colour as the game would show it (reviews),
        or neutral (None: the atlas's colour pass)."""
        rgb = team_tint(team) if team is not None else (TEAM_BASE,) * 3
        for o in self.team_objects():
            for m in o.data.materials:
                if m.get("team_colour"):
                    m.diffuse_color = tuple(rgb) + (1.0,)

    def gait_probes(self, actions, samples=(0, 8, 16, 24)):
        sc = self.sc
        probes = [(self.s0, 0.0)]
        for action in actions:
            saddles = [br.saddle_frame(sc.horse_pose(action, k), self.s0, self.torso_rest) for k in range(32)]
            absorb = br.absorb_pitch(saddles)
            probes += [(saddles[k], absorb[k]) for k in samples]
        sc.horse_rest()
        return probes


def crossings(objs, tree):
    return bm.crossings(objs, tree)


def pose_gap(a, b, worst=False):
    """The largest angle (deg) between the same bone's armature-space rotation in two poses (fingers left out)."""
    def ang(n):
        d = math.degrees(a.m[n].to_quaternion().rotation_difference(b.m[n].to_quaternion()).angle)
        return min(d, 360.0 - d)
    n = max((n for n in a.order if not n.startswith(("index", "middle", "ring", "pinky", "thumb"))), key=ang)
    return (round(ang(n), 1), n) if worst else round(ang(n), 1)


def horse_gap(a, b, worst=False):
    """The largest angle (deg) between the same horse bone's rotation in two poses (armature space)."""
    def ang(n):
        d = math.degrees(a[n].to_quaternion().rotation_difference(b[n].to_quaternion()).angle)
        return min(d, 360.0 - d)
    n = max(a, key=ang)
    return (round(ang(n), 1), n) if worst else round(ang(n), 1)


def blend_basis(a, b, w):
    """Bone transforms blended: translations lerped, rotations slerped the short way."""
    out = {}
    for n in a:
        ta, qa, _ = a[n].decompose()
        tb, qb, _ = b[n].decompose()
        if qa.dot(qb) < 0.0:
            qb = -qb
        out[n] = Matrix.Translation(ta.lerp(tb, w)) @ qa.slerp(qb, w).to_matrix().to_4x4()
    return out


def tree_of(objs):
    return bm.tree_of(objs)
