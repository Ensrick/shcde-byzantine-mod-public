"""The barding's room on the Kenchoo horse (the author, 2026-09-27, of the installed Kenchoo Cataphract: "the armor
on the backside, seems to clip with the new horse model, we may need to give the armor more space").

cat_common.build_barding makes the shell from the horse's own skin: the vertices whose strongest bone is one of
the trunk's, neck's and haunches' (as the Quaternius horse is weighted), pushed 12 mm out along their normals and
skinned with it. The Kenchoo body is weighted and built differently, so on it the shell hid inside the horse over
the haunches and the croup (the horse showed where the armour should be, a few plates poking through):
- its outer skin there belongs mostly to bones that set leaves out: Body (the barrel) and BackShoulder.L/R (the
  hips and the croup's sides); what the set keeps there are inner, overlapping pieces of the body (it is 24
  separate pieces), so their copies stay under the outer skin;
- its normals point inward in patches (638 of 13,443 faces, most under the belly), so the 12 mm push went inward
  there.
In the gallop the thighs and the hips then swung through the shell and the rear skirt panels' tops as well.
Installed for the Kenchoo candidate only (unit_cataphract_kenchoo, KENCHOO_BARDING_ROOM); cat_common, the
production Quaternius Cataphract and cat_horse's pinned source are unchanged. The Kenchoo shell (build_shell):
- keeps the bones' set plus Body and BackShoulder.L/R, and of those only the skin on the outside of the horse (a
  ray out from it leaves the body), with the saddle cloth's hole and the parting as before; it ends at the hem line
  and higher where the skirt hangs over it and the legs swing up under it (LOW_CUT), and leaves out the strip
  under the belly between the hind legs (hidden from the game camera, where the thighs meet);
- turns every normal outward (away from the spine's and the neck's bones) and pushes the shell SHELL_OFF out;
- keeps SHELL_CLEAR clear of the posed body in every frame: a Shrinkwrap after its Armature onto a copy of the body
  whose normals are turned outward the same way (the body itself is only read).
The skirt (cat_horse.KenchooSkirt): its top line SKIRT_OFF off the skin, outside the shell, raised over the stifles
(SKIRT_TOP); each panel swings as far as the legs and the shell need (every point in its reach, up to SKIRT_CAP),
leaving out only what is at its hinge, which a swing cannot clear; shown at least that far out in every frame.
Where the body still goes through the barding (only in the deaths: the legs folded against it, the down side
pressed to the ground), the barding gives way in that frame (resolve): the shell's faces the body crosses are
left out, and a skirt panel the body or the shell crosses folds away to its hinge.
Checked over every frame of family A's walk, gallop, idle, melee and celebrate (106) and both deaths (48): no
crossing of the horse with the shell or the skirt, or of the shell with the skirt; in the states nothing gives
way, in the deaths up to 44 shell vertices and 3 panels in the frames lying down.
"""

import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

KEEP_EXTRA = ("Body", "BackShoulder.L", "BackShoulder.R")   # the Kenchoo skin's outer bones build_barding leaves out
SPINE = ("Body", "Torso", "Torso2", "Torso3", "Back", "Neck1", "Neck2", "Neck3")   # "outward": away from these bones
SHELL_OFF = 0.02                # m: the shell off the skin at rest (cat_common: 0.012)
SHELL_CLEAR = 0.02              # m: the least clearance kept in motion (Shrinkwrap)
SHELL_WRAP = True
SHELL_SUBDIV = 0                # the shell subdivided (simple) before the Shrinkwrap
OUTER_RAY = 0.35                # m: a skin vertex whose outward ray meets the body within this is inside it
BELLY = {"x": 0.14, "z": 0.86, "y": (-0.15, 0.62)}   # the strip under the belly between the hind legs: left out
# the shell ends at the hem line (the skirt hangs over the flanks and the chest below it; behind the skirt the thighs
# swing up to it), higher over the stifles, where the thighs swing forward under the rear panels in the gallop, and
# up to the rear panels' hinges under them, where the hips bulge out: ((y from, y to), below this height), rest, the
# horse's space
LOW_CUT = (((-9.0, 9.0), 0.95), ((-0.10, 0.12), 1.08), ((0.12, 0.31), 1.18), ((-9.0, -0.55), 1.10))
# the skirt's top line (cat_common.SKIRT_TOP: (y, height)) raised over the stifles, so the thighs' swing is below the
# rear panels' hinges and in their reach
SKIRT_TOP = ((-0.55, 1.08), (-0.40, 1.03), (0.00, 1.06), (0.12, 1.16), (0.30, 1.24), (0.62, 1.26))
SKIRT_OFF = 0.06                # m: the skirt's top line off the skin (cat_common: 0.035), outside the shell
SKIRT_CAP = math.radians(80.0)  # the most a panel swings out for the legs
HINGE_SKIP = 0.02               # m: skin this close under a panel's top edge is left to the top line's offset


def install(cc):
    """Patch this Kenchoo process's cat_common (the pinned copy cat_horse loads): the Kenchoo shell, the skirt's top
    line and its panels' need, and the skirt shown clear of the legs."""
    if getattr(cc, "_kenchoo_barding_room", False):
        return
    cc.build_barding = lambda sc, back_z, *a, **k: build_shell(cc, sc, back_z, *a, **k)
    cc.SKIRT_OFF = SKIRT_OFF
    cc.SKIRT_TOP = SKIRT_TOP
    cc.Skirt.need = skirt_need
    shown = cc.Skirt.show

    def show(self, hp, theta=None, ground_z=None):
        """Skirt.show with every panel at least as far out as the legs and the shell need in this very frame (the
        simulated swing lags its push by a step, and it knows only the skin); then the barding cleared of the body
        where no swing or push can (resolve)."""
        if theta is not None:
            mw = self.sc.horse.matrix_world
            down = (mw.to_3x3().inverted() @ Vector((0.0, 0.0, -1.0))).normalized()
            fr = self.pose(hp, tuple(down))
            theta = np.maximum(np.array(theta, dtype=float), self.need(fr, _skin_and_shell(self)))
        out = shown(self, hp, theta, ground_z)
        resolve(self)
        return out

    cc.Skirt.show = show
    cc._kenchoo_barding_room = True


HIDE = "Kenchoo_Room_Hide"           # the shell's vertex group the Mask modifier leaves out, frame by frame
LAST = {"shell_hidden": 0, "panels_folded": []}     # what resolve did in the frame shown last


def _evaluated(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    M = np.array(ev.matrix_world)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    me.calc_loop_triangles()
    tr = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", tr)
    ev.to_mesh_clear()
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], tr.reshape(-1, 3)


def resolve(skirt):
    """Where the horse still goes through the barding (a death: the legs folded against it, the down side pressed
    to the ground), the barding gives way: the shell's faces the body crosses are left out (the Mask), and a skirt
    panel the body or the shell crosses folds away to its hinge. In the gaits, the idle, the melee and the
    celebrate nothing crosses and nothing gives way (LAST, the checks)."""
    shell = bpy.data.objects.get("Cataphract_Barding")
    group = shell.vertex_groups.get(HIDE) if shell is not None else None
    LAST["shell_hidden"], LAST["panels_folded"] = 0, []
    if group is None:
        return
    group.remove(list(range(len(shell.data.vertices))))
    bpy.context.view_layer.update()
    hco, htr = _evaluated(skirt.sc.horse_mesh)
    H = BVHTree.FromPolygons(hco.tolist(), htr.tolist(), all_triangles=True)
    sco, s_tr = _evaluated(shell)
    S = BVHTree.FromPolygons(sco.tolist(), s_tr.tolist(), all_triangles=True)
    hide = sorted({int(v) for s, _h in S.overlap(H) for v in s_tr[s]})
    if hide:
        group.add(hide, 1.0, "REPLACE")
        LAST["shell_hidden"] = len(hide)
        bpy.context.view_layer.update()
        sco, s_tr = _evaluated(shell)
        S = BVHTree.FromPolygons(sco.tolist(), s_tr.tolist(), all_triangles=True)
    kco, ktr = _evaluated(skirt.obj)
    n = len(skirt.rest)
    folded = []
    for i, p in enumerate(skirt.panels):
        a, b = p["block"]
        sel = np.where(((ktr % n) >= a).all(axis=1) & ((ktr % n) < b).all(axis=1))[0]
        if not len(sel):
            continue
        P = BVHTree.FromPolygons(kco.tolist(), ktr[sel].tolist(), all_triangles=True)
        if P.overlap(H) or P.overlap(S):
            folded.append(i)
    if folded:
        co = np.empty(len(skirt.obj.data.vertices) * 3)
        skirt.obj.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        for i in folded:
            a, b = skirt.panels[i]["block"]
            co[a:b] = co[a:b].mean(axis=0)
        skirt.obj.data.vertices.foreach_set("co", co.ravel())
        skirt.obj.data.update()
        bpy.context.view_layer.update()
        LAST["panels_folded"] = folded


def _skin_and_shell(skirt):
    """The horse's evaluated skin and the barding shell's, in the horse armature's space (Skirt.skin's)."""
    skin = skirt.skin()
    shell = bpy.data.objects.get("Cataphract_Barding")
    if shell is None:
        return skin
    dg = bpy.context.evaluated_depsgraph_get()
    ev = shell.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    M = np.array(skirt.sc.horse.matrix_world.inverted() @ shell.matrix_world)
    return np.vstack([skin, co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]])


def _spine(sc, body):
    """The spine's and neck's bones as segments in the body's object space (rest)."""
    arm = sc.horse
    to_body = body.matrix_world.inverted() @ arm.matrix_world
    return [(np.array(to_body @ b.head_local), np.array(to_body @ b.tail_local))
            for b in arm.data.bones if b.name in SPINE]


def _outward(points, normals, segs):
    """The normals turned away from the nearest spine bone (the skin's own normals point inward in patches)."""
    best, near = np.full(len(points), np.inf), np.zeros_like(points)
    for a, b in segs:
        ab = b - a
        t = np.clip(((points - a) @ ab) / max(float(ab @ ab), 1e-12), 0.0, 1.0)
        q = a + t[:, None] * ab
        d = np.linalg.norm(points - q, axis=1)
        closer = d < best
        best[closer], near[closer] = d[closer], q[closer]
    sign = np.where(np.einsum("ij,ij->i", normals, points - near) < 0.0, -1.0, 1.0)
    return normals * sign[:, None]


def build_shell(cc, sc, back_z, row=None, line=None, name="Cataphract_Barding"):
    """cat_common.build_barding for the Kenchoo body (the module's notes): its rows of plates, dark lines and
    leather hem as there."""
    br = cc.br
    row = cc.BARDING_ROW if row is None else row
    line = cc.BARDING_LINE if line is None else (line or None)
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
            "Neck1", "Neck2", "Neck3"} | set(KEEP_EXTRA)
    segs = _spine(sc, src)
    bm_ = bmesh.new()
    bm_.from_mesh(me)
    bm_.normal_update()
    bm_.verts.ensure_lookup_table()
    co = np.array([list(v.co) for v in bm_.verts])
    nrm = _outward(co, np.array([list(v.normal) for v in bm_.verts]), segs)
    tree = BVHTree.FromBMesh(bm_)
    y0, y1 = BELLY["y"]
    keep = set()
    for v in bm_.verts:
        dv = me.vertices[v.index]
        if not dv.groups:
            continue
        g = names[max(dv.groups, key=lambda e: e.weight).group]
        p = v.co
        under_saddle = abs(p.x) < 0.21 and p.z > back_z - 0.09 and abs(p.y - br.SADDLE_Y) < 0.33
        behind = p.y > cc.BARDING_REAR[0] and p.z < cc.BARDING_REAR[1]
        belly = abs(p.x) < BELLY["x"] and p.z < BELLY["z"] and y0 < p.y < y1
        low = any(ya <= p.y <= yb and p.z < zc for (ya, yb), zc in LOW_CUT)
        if g not in body or under_saddle or behind or belly or low:
            continue
        n = Vector(nrm[v.index])
        hit = tree.ray_cast(p + n * 0.004, n, OUTER_RAY)[0]
        if hit is None:                                  # on the outside of the horse
            keep.add(v.index)
    bmesh.ops.delete(bm_, geom=[v for v in bm_.verts if v.index not in keep], context="VERTS")
    top = max(v.co.z for v in bm_.verts)
    cuts = [cc.BARDING_HEM]
    while cuts[-1] < top:
        cuts += [cuts[-1] + line, cuts[-1] + row] if line else [cuts[-1] + row]
    for z in cuts:
        bmesh.ops.bisect_plane(bm_, geom=bm_.verts[:] + bm_.edges[:] + bm_.faces[:], dist=1e-5,
                               plane_co=(0.0, 0.0, z), plane_no=(0.0, 0.0, 1.0))
    bm_.normal_update()
    faces = list(bm_.faces)
    fco = np.array([list(f.calc_center_median()) for f in faces])
    fout = _outward(fco, np.array([list(f.normal) for f in faces]), segs)

    def band(k, f):
        z = fco[k][2]
        if z < cc.BARDING_HEM:
            return 2
        if fout[k][2] > 0.8:                             # level tops (croup, crest) stay plain: no rings of lines
            return 1
        kk, r = divmod(z - cc.BARDING_HEM, row)
        return (0 if r < line else 1) if line else int(kk) % 2

    rows = [band(k, f) for k, f in enumerate(faces)]
    vco = np.array([list(v.co) for v in bm_.verts])
    vout = _outward(vco, np.array([list(v.normal) for v in bm_.verts]), segs)
    for v, n in zip(bm_.verts, vout):
        v.co += Vector(n) * SHELL_OFF
    bm_.to_mesh(me)
    bm_.free()
    me.materials.clear()
    for k, rgb in enumerate(cc.BARDING):
        me.materials.append(cc.material(f"cat_barding_{k}", rgb))
    me.polygons.foreach_set("material_index", rows)
    me.update()
    if SHELL_WRAP:
        if SHELL_SUBDIV:
            sub = obj.modifiers.new("Kenchoo_Room_Subdivide", "SUBSURF")
            sub.subdivision_type, sub.levels, sub.render_levels = "SIMPLE", SHELL_SUBDIV, SHELL_SUBDIV
        sw = obj.modifiers.new("Kenchoo_Room", "SHRINKWRAP")
        sw.target = _collider(sc, src, arm.object, segs)
        sw.wrap_method = "NEAREST_SURFACEPOINT"
        sw.wrap_mode = "OUTSIDE_SURFACE"
        sw.offset = SHELL_CLEAR
    obj.vertex_groups.new(name=HIDE)                     # resolve: faces the body still crosses, frame by frame
    mask = obj.modifiers.new("Kenchoo_Room_Resolve", "MASK")
    mask.mode, mask.vertex_group, mask.invert_vertex_group, mask.threshold = "VERTEX_GROUP", HIDE, True, 0.5
    return obj


def _collider(sc, src, armature, segs):
    """A copy of the body, skinned the same, its faces turned outward (the Shrinkwrap's inside and outside);
    never rendered."""
    me = src.data.copy()
    me.name = "Kenchoo_Barding_Collider_Mesh"
    bm_ = bmesh.new()
    bm_.from_mesh(me)
    bm_.normal_update()
    faces = list(bm_.faces)
    fco = np.array([list(f.calc_center_median()) for f in faces])
    fn = np.array([list(f.normal) for f in faces])
    out = _outward(fco, fn, segs)
    flip = [f for f, a, b in zip(faces, fn, out) if a @ b < 0.0]
    bmesh.ops.reverse_faces(bm_, faces=flip)
    bm_.to_mesh(me)
    bm_.free()
    obj = bpy.data.objects.new("Kenchoo_Barding_Collider", me)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = src.parent
    obj.matrix_parent_inverse = src.matrix_parent_inverse.copy()
    obj.matrix_basis = src.matrix_basis.copy()
    for g in src.vertex_groups:
        obj.vertex_groups.new(name=g.name)
    obj.modifiers.new("Armature", "ARMATURE").object = armature
    obj.hide_render = True
    obj.display_type = "WIRE"
    return obj


def skirt_need(self, fr, skin):
    """Skirt.need with every skin point in a panel's reach (not the 90 % KenchooSkirt kept) and the swing up to
    SKIRT_CAP (not 45 deg), leaving out the skin within HINGE_SKIP under the panel's top edge."""
    from cat_common import SKIN_CLEAR
    rel = skin[None, :, :] - fr["M"][:, None, :]
    a = np.einsum("pvi,pi->pv", rel, fr["h"])
    q = rel - a[..., None] * fr["h"][:, None, :]
    qu, qn = np.einsum("pvi,pi->pv", q, fr["u"]), np.einsum("pvi,pi->pv", q, fr["n"])
    rho = np.hypot(qu, qn)
    ok = (np.abs(a) <= self.W[:, None] / 2 + SKIN_CLEAR) & (qu > HINGE_SKIP) & (rho < self.L[:, None] + SKIN_CLEAR)
    req = np.arctan2(qn, qu) + np.arcsin(np.clip(SKIN_CLEAR / np.maximum(rho, 1e-6), 0.0, 1.0))
    return np.minimum(np.where(ok, req, -np.inf).max(axis=1), SKIRT_CAP)
