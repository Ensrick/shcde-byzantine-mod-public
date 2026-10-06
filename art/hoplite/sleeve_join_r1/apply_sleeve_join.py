"""Hoplite sleeve join R1: extend each padded forearm sleeve up under the tunic sleeve.

Author, 2026-10-05: "He has a gap between the sleeves and the arms. The model needs to be repaired."
Cause (measured on the R16 dig scene and the finished buckle_metal look, identical tunic/sleeve
geometry): the tunic linen sleeve fully covers the upper arm only to ~60% of shoulder->elbow
(hem partial to ~70%); the padded sleeve begins at ~81-85%. The finished look shows bare skin in
that band; the dig scenes mask covered skin, so the band is see-through.

Repair: add RINGS new loops above each padded sleeve's top boundary, tapering from the existing
top radius into the space between skin and tunic, ending at T_TOP. New vertices copy skin weights
from the nearest tunic linen vertex (blended with the old top ring for the first loop), so both
layers deform alike. Existing sleeve vertices, faces, UVs and weights are not changed; nothing
else in the scene is touched. UVs on new faces extrapolate each column's existing UV direction.

Usage (headless): blender -b IN.blend --python apply_sleeve_join.py -- OUT.blend REPORT.json
"""
import bpy, bmesh, json, sys, math, hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

T_TOP = 0.48          # top of extension, fraction of rest shoulder->elbow
RINGS = 4
SKIN_CLEAR = 0.003    # sleeve mid-surface clearance outside skin (solidify is +-1.5 mm)
TUNIC_CLEAR = 0.0035  # sleeve mid-surface clearance inside tunic
MIN_R = 0.028         # never collapse the tube toward the bone axis
RIG = 'Shared_Humanoid_CC0_Rig'


def raw_bvh(obj, rig, material_filter=None):
    """Rest-pose BVH in rig space, armature only (no mask/solidify/subsurf)."""
    dg = bpy.context.evaluated_depsgraph_get()
    keep = {m.name: m.show_viewport for m in obj.modifiers}
    for m in obj.modifiers:
        m.show_viewport = m.type == 'ARMATURE'
    dg.update()
    e = obj.evaluated_get(dg)
    me = e.to_mesh()
    T = rig.matrix_world.inverted() @ e.matrix_world
    verts = [T @ v.co for v in me.vertices]
    polys = []
    for p in me.polygons:
        mat = obj.material_slots[p.material_index].material if obj.material_slots else None
        if material_filter is None or (mat and material_filter in mat.name):
            polys.append(list(p.vertices))
    e.to_mesh_clear()
    for m in obj.modifiers:
        m.show_viewport = keep[m.name]
    dg.update()
    return BVHTree.FromPolygons(verts, polys), verts


def mesh_hash(o):
    me = o.data
    g = {'v': [tuple(round(x, 6) for x in v.co) for v in me.vertices], 'f': [tuple(f.vertices) for f in me.polygons],
         'w': [[(o.vertex_groups[a.group].name, round(a.weight, 5)) for a in v.groups] for v in me.vertices]}
    return hashlib.sha256(json.dumps(g).encode()).hexdigest()


def extend_side(rig, side, tunic_bvh, tunic_verts, tunic_obj, skin_bvh, report):
    s = side.lower()
    o = bpy.data.objects['Byzantine_Padded_Sleeve_' + side]
    assert o.get('hoplite_sleeve_join') is None, 'Sleeve join already applied to ' + o.name
    b = rig.data.bones['upperarm_' + s]
    h, tl = b.head_local.copy(), b.tail_local.copy()
    ax = (tl - h).normalized()
    L = (tl - h).length
    M = rig.matrix_world.inverted() @ o.matrix_world      # object -> rig (rest)
    MI = M.inverted()

    def tr(p):
        d = (p - h).dot(ax)
        return d / L, (p - h) - ax * d

    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    deform = bm.verts.layers.deform.verify()
    uvl = bm.loops.layers.uv.active
    boundary = [e for e in bm.edges if e.is_boundary]
    # Group boundary edges into loops; choose the loop nearest the shoulder.
    loops = []
    seen = set()
    for e in boundary:
        if e in seen:
            continue
        comp, stack = [], [e]
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            comp.append(x)
            for v in x.verts:
                for y in v.link_edges:
                    if y.is_boundary and y not in seen:
                        stack.append(y)
        loops.append(comp)
    top = min(loops, key=lambda c: sum(tr(M @ v.co)[0] for e in c for v in e.verts) / (2 * len(c)))
    # Order the top loop.
    vs = {v for e in top for v in e.verts}
    # Deterministic walk (lowest index first, toward its lower-index neighbour) so every scene with the
    # same source sleeve gets the same vertex order and the same fingerprint.
    start = min(vs, key=lambda v: v.index)
    order = [start]
    prev = None
    while True:
        cur = order[-1]
        nxt = sorted((x.other_vert(cur) for x in cur.link_edges if x in top and x.other_vert(cur) is not prev), key=lambda v: v.index)
        nxt = [x for x in nxt if x is not order[0] or len(order) == len(vs)]
        if not nxt or nxt[0] is order[0]:
            break
        prev = cur
        order.append(nxt[0])
    assert len(order) == len(vs), ('Top boundary is not a simple loop', len(order), len(vs))
    n = len(order)
    # Column "down" neighbour (non-boundary edge going toward the elbow) for UV extrapolation.
    base = []
    for v in order:
        p = M @ v.co
        t0, rad = tr(p)
        r0 = rad.length
        dirn = rad.normalized()
        base.append((v, t0, r0, dirn))
    # UV per column from the face adjacent to each top edge (avoids seam ambiguity).
    edge_uv = []
    for i in range(n):
        a, c = order[i], order[(i + 1) % n]
        e = bm.edges.get((a, c))
        f = e.link_faces[0]
        uv = {}
        for lp in f.loops:
            uv[lp.vert] = lp[uvl].uv.copy() if uvl else None
        # Down direction in UV: from the face's other corners toward this edge.
        others = [lp for lp in f.loops if lp.vert not in (a, c)]
        if uvl and others:
            mid_edge = (uv[a] + uv[c]) / 2
            mid_other = sum((lp[uvl].uv for lp in others), type(mid_edge)((0, 0))) / len(others)
            step = mid_edge - mid_other
        else:
            step = None
        winding = [lp.vert for lp in f.loops]
        ia = winding.index(a)
        forward = winding[(ia + 1) % len(winding)] is c   # existing face traverses a->c
        edge_uv.append((uv.get(a), uv.get(c), step, forward))
    # Weight source: nearest tunic linen vertex.
    from mathutils.kdtree import KDTree
    linen_ids = set()
    for p in tunic_obj.data.polygons:
        mat = tunic_obj.material_slots[p.material_index].material
        if mat and 'Linen' in mat.name:
            linen_ids.update(p.vertices)
    # Weight donors: the tunic's own sleeve tube on this side (upper-arm dominated), never torso
    # vertices near the armpit, whose spine/clavicle weights stretch the sleeve toward the body.
    ua = tunic_obj.vertex_groups['upperarm_' + s].index
    linen_ids = {i for i in linen_ids if any(g.group == ua and g.weight >= .6 for g in tunic_obj.data.vertices[i].groups)}
    assert len(linen_ids) > 50, ('Too few tunic sleeve donors', side, len(linen_ids))
    kd = KDTree(len(linen_ids))
    for i in linen_ids:
        kd.insert(tunic_verts[i], i)
    kd.balance()
    tunic_groups = {g.index: g.name for g in tunic_obj.vertex_groups}

    def tunic_weights(p):
        acc = {}
        tot = 0
        for co, idx, dist in kd.find_n(p, 4):
            w = 1 / max(dist, 1e-4)
            tot += w
            for a in tunic_obj.data.vertices[idx].groups:
                nm = tunic_groups[a.group]
                if nm in rig.data.bones and rig.data.bones[nm].use_deform:
                    acc[nm] = acc.get(nm, 0) + a.weight * w
        acc = {k: v / tot for k, v in acc.items()}
        s_ = sum(acc.values())
        return {k: acc[k] / s_ for k in sorted(acc) if acc[k] / s_ > .002}

    def group_index(name):
        g = o.vertex_groups.get(name) or o.vertex_groups.new(name=name)
        return g.index

    rings = [[v for v, *_ in base]]
    samples = []
    for k in range(1, RINGS + 1):
        ring = []
        for j, (v, t0, r0, dirn) in enumerate(base):
            t = t0 - (t0 - T_TOP) * k / RINGS
            c = h + ax * (L * t)
            hs = skin_bvh.ray_cast(c, dirn, .25)
            ht = tunic_bvh.ray_cast(c, dirn, .25)
            rs = hs[3] if hs[0] is not None else None
            rt = ht[3] if ht[0] is not None else None
            assert rs is not None, ('No skin under sleeve extension', side, t)
            if rt is not None:
                # Always just under the tunic where the tunic exists (it is the visible layer there, and in
                # places it dips inside the arm surface). Stay outside the skin only when there is room.
                r = min(r0, rt - TUNIC_CLEAR)
                if rt - TUNIC_CLEAR >= rs + SKIN_CLEAR:
                    r = max(r, rs + SKIN_CLEAR)
                    mode = 'between_skin_and_tunic'
                else:
                    mode = 'under_tunic_inside_skin'
                r = max(r, MIN_R)
            else:
                # Tunic hem is above here in this direction: taper toward the skin.
                frac = k / RINGS
                r = r0 * (1 - frac) + (rs + .006) * frac
                mode = 'below_hem_taper'
            p = c + dirn * r
            nv = bm.verts.new(MI @ p)
            w = tunic_weights(p)
            if k == 1:
                old = {o.vertex_groups[gi].name: wt for gi, wt in v[deform].items()}
                keys = sorted(set(w) | set(old))   # sorted: set order of str varies per process
                w = {kk: .5 * w.get(kk, 0) + .5 * old.get(kk, 0) for kk in keys}
            for nm in sorted(w):
                nv[deform][group_index(nm)] = w[nm]
            ring.append(nv)
            samples.append({'ring': k, 'col': j, 't': round(t, 4), 'skin_r': round(rs, 4), 'tunic_r': None if rt is None else round(rt, 4), 'r': round(r, 4), 'mode': mode})
        rings.append(ring)
    # Faces and UVs.
    new_faces = 0
    for k in range(1, RINGS + 1):
        lo, hi = rings[k - 1], rings[k]
        for i in range(n):
            a0, c0 = lo[i], lo[(i + 1) % n]
            a1, c1 = hi[i], hi[(i + 1) % n]
            ua, uc, step, forward = edge_uv[i]
            # New face must traverse the shared bottom edge opposite to the face below it.
            quad = [c0, a0, a1, c1] if forward else [a0, c0, c1, a1]
            f = bm.faces.new(quad)
            new_faces += 1
            f.material_index = 0
            f.smooth = True
            if uvl and ua is not None and step is not None:
                uvs = {a0: ua + step * (k - 1), c0: uc + step * (k - 1), a1: ua + step * k, c1: uc + step * k}
                for lp in f.loops:
                    lp[uvl].uv = uvs[lp.vert]
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    o['hoplite_sleeve_join'] = 'R1 2026-10-05: %d loops to t=%.2f under tunic' % (RINGS, T_TOP)
    modes = {}
    for x in samples:
        modes[x['mode']] = modes.get(x['mode'], 0) + 1
    report[side] = {'top_loop_vertices': n, 'new_vertices': n * RINGS, 'new_faces': new_faces,
                    'old_top_t_range': [round(min(b_[1] for b_ in base), 4), round(max(b_[1] for b_ in base), 4)],
                    'old_top_radius_mean': round(sum(b_[2] for b_ in base) / n, 4), 'placement_modes': modes, 'samples': samples}


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    out_blend, out_report = Path(argv[0]), Path(argv[1])
    src = Path(bpy.data.filepath)
    src_hash = hashlib.sha256(src.read_bytes()).hexdigest()
    rig = bpy.data.objects[RIG]
    pose_pos = rig.data.pose_position
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    tunic = bpy.data.objects['Male_Peasant_Body']
    tunic_bvh, tunic_verts = raw_bvh(tunic, rig, 'Linen')
    skin_bvh, _ = raw_bvh(bpy.data.objects['Male_Peasant_Arms'], rig)
    before = {o.name: mesh_hash(o) for o in bpy.data.objects if o.type == 'MESH'}
    report = {'source': str(src), 'source_sha256': src_hash, 'T_TOP': T_TOP, 'RINGS': RINGS}
    for side in 'LR':
        extend_side(rig, side, tunic_bvh, tunic_verts, tunic, skin_bvh, report)
    rig.data.pose_position = pose_pos
    bpy.context.view_layer.update()
    after = {o.name: mesh_hash(o) for o in bpy.data.objects if o.type == 'MESH'}
    changed = sorted(n for n in before if before[n] != after.get(n))
    assert changed == ['Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R'], changed
    report['changed_meshes'] = changed
    report['unchanged_meshes'] = len(before) - len(changed)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend), compress=True)
    assert hashlib.sha256(src.read_bytes()).hexdigest() == src_hash, 'Source scene changed'
    report['output'] = str(out_blend)
    report['output_sha256'] = hashlib.sha256(out_blend.read_bytes()).hexdigest()
    out_report.write_text(json.dumps(report, indent=1))
    print('SLEEVE_JOIN_APPLIED', json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != 'samples'}) for k, v in report.items()}), flush=True)


main()
