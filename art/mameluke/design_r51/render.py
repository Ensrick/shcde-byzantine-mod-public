"""R51 step 5: replay the closed gallop barding loop in the Mameluke riding scene with the Cataphract R53 form.

Form treatment copied from canter_current_r53/render.py: physics surfaces with their source's effective materials,
leather edge strips rebuilt every frame from the simulated border (boundary edges below z 1.18 at loop phase 0,
18 mm wide, 2 mm off the surface, 3 mm solidify, the old hem's material), SIMPLE subdivision level 1, 4 mm outward
(offset 1) shell thickness, smooth shading; the old Surface-Deform trims of R6/R7/front driver are hidden.
Checks (R53 verify): every loop sample's rendered armour against the horse's selected leg triangles; slit opening.

Modes (args after '--', comma separated by the wrapper): variant=lance, step=2, modes=shot+cycle+stills, verify=0|1
  shot   : the R50 riding forward shot (t = i/30, i < 120, every `step`), barding at gallop phase (t mod 0.8)*40,
           linearly interpolated between the 33 closed-loop samples; game and side views (R50 cameras).
  cycle  : one gallop cycle at the 32 exact simulated phases, upper body held at t=0 (as captured); game/side/front.
  stills : before (R50 as rendered) / after (physics) at the phase of widest front opening; game/side/front.
Run from the shcde-byzantine-mod root with the Border Rider reference scene open (see README).
"""
import sys, json, math
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import mameluke_scene as ms

W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
VARIANT = ARGS.get('variant', 'lance'); STEP = int(ARGS.get('step', '2'))
MODES = ARGS.get('modes', 'shot+cycle+stills').split('+'); VERIFY = ARGS.get('verify', '0') == '1'
ARMOR = ['Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R7_Hind_Quarter_Armor']
EDGE_MAX_Z = 1.18
sha = ms.sha

# cache=loop (default): the closed loop, hash-checked against loop_closure.json.
# cache=raw : the last 33 native samples WITHOUT seam closure (review evidence when the closure gate refuses);
#             outputs go to review_raw_unclosed/ and sample 32 != sample 0 (visible jump at each 0.8 s wrap).
# cache=nolegs : R51b closed loop of the bake without the rider's legs in the collision set (physics.py
#             colliders=nolegs), hash-checked against loop_closure_nolegs.json; outputs in review_nolegs/.
CACHE = ARGS.get('cache', 'loop')
# cache=r51c : R51c closed loop (fitted parts pinned to their skinned + shrinkwrapped surface, free curtain simulated,
#             rider legs out of collision); outputs in review_r51c/, stirrups re-hung to his feet.
# cache=<name>_raw (e.g. r51c_raw): that bake's last 33 native samples, unclosed, for measurement (review_<name>_raw/).
SUFFIX = {'nolegs': '_nolegs', 'r51c': '_r51c', 'r51c_raw': '_r51c', 'r51c20': '_r51c20', 'r51c20_raw': '_r51c20',
          'r51d': '_r51d', 'r51d_raw': '_r51d', 'r51e': '_r51e', 'r51f': '_r51f', 'r51g': '_r51g', 'r51i': '_r51i', 'r51j': '_r51j'}.get(CACHE, '')
SKIP = ARGS.get('skip_checks', '0') == '1'                     # stills-only runs (e.g. the R51c 'before' close-ups)
settings = json.loads((HERE / f'physics_settings{SUFFIX}.json').read_text())
if CACHE.endswith('_raw'):
    loop = np.load(W / f'native_physics_raw{SUFFIX}.npz'); OUT = W / f'review{SUFFIX}_raw_unclosed'; RECEIPT = HERE / f'review_receipt{SUFFIX}_raw_unclosed.json'
elif CACHE == 'raw':
    loop = np.load(W / 'native_physics_raw.npz'); OUT = W / 'review_raw_unclosed'; RECEIPT = HERE / 'review_receipt_raw_unclosed.json'
else:
    closure = json.loads((HERE / f'loop_closure{SUFFIX}.json').read_text())
    assert sha(W / f'native_physics_raw{SUFFIX}.npz') == closure['native_sha256'] and sha(W / f'native_physics_loop{SUFFIX}.npz') == closure['loop_sha256'], 'Stale loop cache'
    loop = np.load(W / f'native_physics_loop{SUFFIX}.npz')
    OUT = W / f'review{SUFFIX}' if SUFFIX else W; RECEIPT = HERE / f'review_receipt{SUFFIX}.json'
if 'tag' in ARGS: RECEIPT = RECEIPT.with_name(RECEIPT.stem + '_' + ARGS['tag'] + '.json')
if 'outdir' in ARGS: OUT = W / ARGS['outdir']                  # e.g. review_r51h
# fix_bindings=1 re-points R50's hidden gear dependencies to the scene horse/rider (mameluke_scene.fix_bindings).
# Default on for nolegs; off for the earlier modes, whose 'before' stills show R50 as rendered.
FIX = ARGS.get('fix_bindings', '1' if CACHE in ('nolegs', 'r51c', 'r51c_raw', 'r51c20', 'r51c20_raw', 'r51d', 'r51d_raw', 'r51e', 'r51f', 'r51g', 'r51i', 'r51j') else '0') == '1'
# stirrups=rehang (default for r51c): the R6 irons and leathers follow the balls of his (Border Rider) feet.
STIRRUPS = ARGS.get('stirrups', 'rehang' if CACHE in ('r51c', 'r51c_raw', 'r51c20', 'r51c20_raw', 'r51d', 'r51d_raw', 'r51e', 'r51f', 'r51g', 'r51i', 'r51j') else 'r6')
# R51d rigid (fastened) vertex ids per armour piece, from rigid_partition.py (physics vertex order, no refinement).
RIG = {}
if SUFFIX in ('_r51d', '_r51e', '_r51f', '_r51g', '_r51i', '_r51j'):
    _rp = np.load(W / f'rigid_partition{SUFFIX}.npz')
    RIG = {'Cataphract_R6_Front_Quarter_Armor': np.where(_rp['rigid_R6'])[0], 'Cataphract_R7_Hind_Quarter_Armor': np.where(_rp['rigid_R7'])[0]}
capture = np.load(W / 'capture.npz')
receipt = json.loads((HERE / 'capture_receipt.json').read_text())
UPPER_T = float(receipt['upper'].split('(s, ')[1].split(')')[0])

m = ms.build(VARIANT)
by, scene, rig, horse = m['by_name'], bpy.context.scene, m['rig'], m['horse']
forward, base = m['forward'], m['base']
bindings = m['fix_bindings']() if FIX else None
print('## bindings fixed', json.dumps(bindings), flush=True)

names = [settings['garments'][n]['output_object'] for n in ARMOR]
with bpy.data.libraries.load(str(W / f'Native_Physics_Baked_R51{SUFFIX}.blend'), link=False) as (src, dst):
    dst.objects = names
garments = {}; edges = {}; material_bindings = {}; edge_info = {}
for source, ob in zip(ARMOR, dst.objects):
    scene.collection.objects.link(ob); ob.hide_render = False; ob.hide_viewport = False
    ob.parent = None; ob.matrix_world = Matrix.Identity(4)
    source_ob = by[source]
    material_bindings[source] = {'source_effective': [{'link': s.link, 'material': s.material.name if s.material else None} for s in source_ob.material_slots],
                                 'uv_maps': [uv.name for uv in ob.data.uv_layers]}
    assert len(ob.material_slots) == len(source_ob.material_slots)
    for i, slot in enumerate(source_ob.material_slots): ob.material_slots[i].link = 'DATA'; ob.material_slots[i].material = slot.material
    for mat in ob.data.materials:
        if mat and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == 'UVMAP': assert ob.data.uv_layers.get(node.uv_map), ('Missing approved shader UVs', source, node.uv_map)
    for x in list(ob.modifiers): ob.modifiers.remove(x)
    assert len(ob.data.vertices) == loop[source].shape[1], (source, len(ob.data.vertices), loop[source].shape)
    garments[source] = ob
    counts = {}; adj = {}
    for p in ob.data.polygons:
        for a, b in p.edge_keys:
            k = tuple(sorted((a, b))); counts[k] = counts.get(k, 0) + 1; adj[k] = tuple(p.vertices)
    q = loop[source][0]
    all_boundary = [k for k, v in counts.items() if v == 1]
    boundary = [(k, adj[k]) for k in all_boundary if min(q[k[0], 2], q[k[1], 2]) < EDGE_MAX_Z]
    verts = []; faces = []
    for j, ((a, b), _) in enumerate(boundary): verts.extend([q[a], q[b], q[b], q[a]]); faces.append(tuple(range(j * 4, j * 4 + 4)))
    me = bpy.data.meshes.new(source + '_Leather_Edges'); me.from_pydata(verts, [], faces); me.update()
    trim = bpy.data.objects.new(source + '_Simulated_Leather_Edges', me); scene.collection.objects.link(trim)
    old = by['Cataphract_R10_Hind_Leather_Hem' if 'Hind' in source else 'Cataphract_R15_Split_Front_Leather_Hem']
    # R53 takes old.data.materials[0]; the Mameluke re-colours some gear through OBJECT-linked slots, so use the
    # hem's effective (displayed) material and record both.
    me.materials.append(old.material_slots[0].material)
    edges[source] = (trim, boundary)
    so = trim.modifiers.new('Leather thickness', 'SOLIDIFY'); so.thickness = .003
    edge_info[source] = {'boundary_edges': len(all_boundary), 'leather_edges_below_z': len(boundary), 'z_limit_m': EDGE_MAX_Z,
                         'hem_material_effective': old.material_slots[0].material.name,
                         'hem_material_data': old.data.materials[0].name if old.data.materials[0] else None}
    sub = ob.modifiers.new('Surface subdivision after simulation', 'SUBSURF'); sub.levels = sub.render_levels = 1
    sub.subdivision_type = 'SIMPLE'
    so = ob.modifiers.new('Original cloth thickness', 'SOLIDIFY'); so.thickness = .004; so.offset = 1.0
    for p in ob.data.polygons: p.use_smooth = True
OLD_TRIMS = [o for o in m['loaded'] if any(x.type == 'SURFACE_DEFORM' and x.target and ('Quarter_Armor' in x.target.name or 'Front_Driver' in x.target.name) for x in o.modifiers)]
print('## form', json.dumps(edge_info), 'old trims', [o.name for o in OLD_TRIMS], flush=True)

# ---- R51c: re-hang the R6 stirrups on his feet --------------------------------------------------------------------
# The Mameluke's legs keep the Border Rider gait pose (balls of the feet on the BR tread, 84/116 mm inboard of the R6
# irons at every phase; investigation.json). Least invasive fix: leave the legs alone; per frame, move each R6 iron
# rigidly so that ball - tread equals the approved Cataphract's mean offset for that side, and shear its leather from
# the unchanged saddle anchor (weight 0 at the top, 1 at the iron). The original tack is hidden in the after state.
import measure_common as mcm
tack = by['Cataphract_R6_Original_Straps_Stirrups']
CAT_OFF = {s: np.array(json.loads((HERE / 'investigation.json').read_text())['cataphract_r53_canter'][f'ball_{s}_minus_tread_mean_m']) for s in 'lr'}
comp = mcm.components(tack); tack_parts = {}
for k in np.unique(comp):
    sel = comp == k; side = 'l' if np.array([list(tack.matrix_world @ tack.data.vertices[i].co) for i in np.where(sel)[0]])[:, 0].mean() > 0 else 'r'
    tack_parts[('iron' if sel.sum() == 20 else 'leather', side)] = sel
assert len(tack_parts) == 4, list(tack_parts)
rehung = tack.copy(); rehung.data = tack.data.copy(); rehung.name = 'R51c_Rehung_R6_Straps_Stirrups'
scene.collection.objects.link(rehung); rehung.parent = None; rehung.matrix_world = Matrix.Identity(4); rehung.hide_render = True
stirrup_rows = {}


def tread(q):
    low = q[q[:, 2] < q[:, 2].min() + .015]; return low.mean(0)


def stirrup_update():
    q = np.array([list(tack.matrix_world @ v.co) for v in tack.data.vertices]); out = q.copy(); rows = {}
    for s in 'lr':
        ball = np.array(rig.matrix_world @ rig.pose.bones['ball_' + s].head)
        iron, leather = tack_parts[('iron', s)], tack_parts[('leather', s)]
        delta = (ball - tread(q[iron])) - CAT_OFF[s]
        out[iron] = q[iron] + delta
        L = q[leather]; w = (L[:, 2].max() - L[:, 2]) / max(L[:, 2].max() - L[:, 2].min(), 1e-9)
        out[leather] = L + w[:, None] * delta
        rows[s] = {'ball_to_r6_tread_mm': float(np.linalg.norm(ball - tread(q[iron])) * 1000),
                   'ball_to_rehung_tread_mm': float(np.linalg.norm(ball - tread(out[iron])) * 1000),
                   'iron_shift_mm': float(np.linalg.norm(delta) * 1000), 'iron_shift_m': delta.round(4).tolist()}
    rehung.data.vertices.foreach_set('co', out.ravel()); rehung.data.update()
    stirrup_rows.update(rows); return rows

PAIRS = None                                                  # front-slit lip pairs, found once from the capture


def slit_pairs():
    n = ARMOR[0]; topo = json.loads((W / 'capture_topology.json').read_text())['topology'][n]
    p = capture['cloth_' + n][0]; cnt = {}
    for f in topo:
        for a, b in zip(f, f[1:] + f[:1]):
            k = tuple(sorted((a, b))); cnt[k] = cnt.get(k, 0) + 1
    bv = sorted({i for k, v in cnt.items() if v == 1 for i in k}); adjacent = set(cnt)
    pairs = [(a, b) for a in bv for b in bv if b > a and (a, b) not in adjacent and np.linalg.norm(p[a] - p[b]) < .015]
    return sorted(pairs, key=lambda ab: p[ab[0], 2])          # lowest (hem) first


PAIRS = slit_pairs(); assert len(PAIRS) >= 10, PAIRS
A = np.array([a for a, b in PAIRS]); B = np.array([b for a, b in PAIRS])


def opening(q):
    d = np.linalg.norm(q[..., A, :] - q[..., B, :], axis=-1) * 1000
    return d


def state(after):
    m['extra_hidden'].clear()
    if after: m['extra_hidden'].update([by[n] for n in ARMOR] + OLD_TRIMS)
    if after and STIRRUPS == 'rehang': m['extra_hidden'].add(tack)
    rehung.hide_render = not (after and STIRRUPS == 'rehang')
    for ob in garments.values(): ob.hide_render = not after
    for trim, _ in edges.values(): trim.hide_render = not after
    m['enforce']()


TAIL = {}                                                     # R51h: rigged tail pieces {name: (copy, positions (32,n,3))}


def set_barding(position):
    """position in gallop phases [0, 32); linear between closed-loop samples (R53 preview uses LINEAR shape keys)."""
    i = int(math.floor(position)) % 32; u = position - math.floor(position)
    for name, ob in garments.items():
        q = (1 - u) * loop[name][i] + u * loop[name][i + 1]
        ob.data.vertices.foreach_set('co', q.ravel()); ob.data.update()
        if name in edges:
            trim, boundary = edges[name]; v = []
            for (a, b), face in boundary:
                center = q[list(face)].mean(axis=0); p = q[a]; r = q[b]
                normal = np.cross(r - p, center - p); normal /= max(np.linalg.norm(normal), 1e-9)
                inside = center - (p + r) * .5; inside /= max(np.linalg.norm(inside), 1e-9)
                off = normal * .002; v.extend([p + off, r + off, r + inside * .018 + off, p + inside * .018 + off])
            trim.data.vertices.foreach_set('co', np.array(v).ravel()); trim.data.update()
    if STIRRUPS == 'rehang': stirrup_update()
    for nm, (cp, TP) in TAIL.items():
        tq = (1 - u) * TP[i % 32] + u * TP[(i + 1) % 32]; cp.data.vertices.foreach_set('co', tq.ravel()); cp.data.update()
    bpy.context.view_layer.update()


horse_mesh = bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
leg_group_ids = {g.index for g in horse_mesh.vertex_groups if 'Leg' in g.name or 'Shoulder' in g.name or g.name.startswith('FF')}
leg_vertices = {v.index for v in horse_mesh.data.vertices if sum(g.weight for g in v.groups if g.group in leg_group_ids) > .5}
horse_mesh.data.calc_loop_triangles()
leg_faces = [tuple(p.vertices) for p in horse_mesh.data.loop_triangles if all(i in leg_vertices for i in p.vertices)]
assert len(leg_vertices) > 1000 and len(leg_faces) > 1000


def leg_tree():
    e = horse_mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
    assert len(me.vertices) == len(horse_mesh.data.vertices)
    q = [e.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear()
    return BVHTree.FromPolygons(q, leg_faces, all_triangles=True)


def mesh_tree(ob):
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles()
    q = [e.matrix_world @ v.co for v in me.vertices]; faces = [tuple(p.vertices) for p in me.loop_triangles]; e.to_mesh_clear()
    return BVHTree.FromPolygons(q, faces, all_triangles=True)


# ---- R51c: horse-body penetration of the RENDERED barding (subdivided, thickened surface and leather strips) -----
FWZ = np.load(W / 'capture_fitted.npz') if (W / 'capture_fitted.npz').exists() else None
NECK_IDS = np.where(sum(FWZ[f'w_R6_{b}'] for b in ('Neck1', 'Neck2', 'Neck3', 'Head')) > .5)[0] if FWZ is not None else np.array([], int)


def body_tree():
    e = horse_mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles()
    q = [e.matrix_world @ v.co for v in me.vertices]; tris = [tuple(x.vertices) for x in me.loop_triangles]; e.to_mesh_clear()
    legflag = [all(i in leg_vertices for i in x) for x in tris]
    return BVHTree.FromPolygons(q, tris, all_triangles=True), legflag


def surface(ob):
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles()
    q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); tris = [tuple(x.vertices) for x in me.loop_triangles]; e.to_mesh_clear()
    return q, tris


def body_hits(tree, legflag, q):
    out = {'leg': [0, 0.], 'body': [0, 0.]}; where = {'leg': [], 'body': []}
    for x in q:
        loc, nrm, fi, dist = tree.find_nearest(Vector(x))
        if loc is None or dist > .35 or (Vector(x) - loc).dot(nrm) >= 0: continue
        votes = 0
        for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
            n, o, dv = 0, Vector(x), Vector(d)
            for _ in range(64):
                hit = tree.ray_cast(o, dv)
                if hit[0] is None: break
                n += 1; o = hit[0] + dv * 1e-5
            votes += n % 2
        if votes < 2: continue
        k = 'leg' if legflag[fi] else 'body'; out[k][0] += 1; out[k][1] = max(out[k][1], dist * 1000); where[k].append(list(x))
    return {k: {'vertices': v[0], 'max_depth_mm': round(v[1], 1)} for k, v in out.items()}, where


def signed_clearance(tree, pts):
    best = 1e9
    for x in pts:
        loc, nrm, fi, dist = tree.find_nearest(Vector(x))
        if loc is None: continue
        best = min(best, dist if (Vector(x) - loc).dot(nrm) >= 0 else -dist)
    return best


# ---- R51b: rider boot/greave penetration by the simulated barding vertices ------------------------------------------
# The rider's left/right boot+greave surfaces are the triangles of 'Cataphract_Varangian_Bracers_Greaves_Boots_R2'
# whose three vertices are leg-labelled (rider_labels.py: dominant bone in the thigh_l / thigh_r subtree; thigh_l is at
# +x). A barding vertex is inside when the nearest-face normal says so AND a ray-parity vote (+x, +y, +z) agrees.
labels = np.load(W / 'rider_collider_labels.npz')
boot_ob = by['Cataphract_Varangian_Bracers_Greaves_Boots_R2']
boot_side = labels['side'][labels['object_index'] == receipt['collider_sources']['Rider'].index(boot_ob.name)]


def boot_trees():
    dg = bpy.context.evaluated_depsgraph_get(); e = boot_ob.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
    q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); tris = [tuple(x.vertices) for x in me.loop_triangles]; e.to_mesh_clear()
    assert len(q) == len(boot_side), (len(q), len(boot_side))
    out = {}
    for s in 'lr':
        f = [x for x in tris if all(boot_side[i] == s for i in x)]
        edges = {}
        for a, b, c in f:
            for k in ((a, b), (b, c), (c, a)):
                k = tuple(sorted(k)); edges[k] = edges.get(k, 0) + 1
        sel = q[boot_side == s]
        out[s] = {'tree': BVHTree.FromPolygons(q.tolist(), f, all_triangles=True), 'lo': sel.min(0) - .01, 'hi': sel.max(0) + .01,
                  'triangles': len(f), 'open_edges': sum(1 for v in edges.values() if v == 1)}
    return out


def crossings(tree, p, d):
    n, o = 0, Vector(p)
    for _ in range(64):
        hit = tree.ray_cast(o, d)
        if hit[0] is None: break
        n += 1; o = hit[0] + d * 1e-5
    return n


def boot_hits(trees, q):
    rows = {}
    for s, b in trees.items():
        idx = np.where(np.all((q > b['lo']) & (q < b['hi']), axis=1))[0]; inside = []; depth = 0.; normal_only = parity_only = 0
        for i in idx:
            loc, nrm, _, dist = b['tree'].find_nearest(Vector(q[i]))
            if loc is None: continue
            by_n = (Vector(q[i]) - loc).dot(nrm) < 0
            by_p = sum(crossings(b['tree'], q[i], Vector(d)) % 2 for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1))) >= 2
            normal_only += by_n and not by_p; parity_only += by_p and not by_n
            if by_n and by_p: inside.append(int(i)); depth = max(depth, dist)
        rows[s] = {'inside_vertices': len(inside), 'max_depth_mm': depth * 1000, 'vertex_ids': inside,
                   'disagreeing_normal_only': int(normal_only), 'disagreeing_parity_only': int(parity_only)}
    return rows


# ---- checks over the 33 loop samples (R53 render.py --verify-only) -------------------------------------------------
state(True)
checks = []; boots = []; boot_mesh_info = None
from mathutils.kdtree import KDTree
for phase in ([] if SKIP else range(33)):
    m['pose'](phase * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(phase)
    legs = leg_tree()
    overlaps = {}; contact_pts = []
    surfaces = {n: surface(ob) for n, ob in garments.items()}
    surfaces.update({n + '_leather_edges': surface(trim) for n, (trim, _) in edges.items()})
    for n, (q, tris) in surfaces.items():
        pairs = BVHTree.FromPolygons(q.tolist(), tris, all_triangles=True).overlap(legs)
        overlaps[n] = len(pairs); contact_pts.extend(q[list(tris[a])].mean(0).tolist() for a, _ in pairs)
    btree, legflag = body_tree(); inside = {}; inside_pts = []
    for n, (q, tris) in surfaces.items():
        inside[n], where = body_hits(btree, legflag, q); inside_pts.extend(where['leg'])
    row = {'phase': phase, 'armor_vs_leg_triangle_pairs': overlaps, 'rendered_inside_horse': inside,
           'leg_contact_centroid': np.array(contact_pts + inside_pts).mean(0).round(3).tolist() if contact_pts or inside_pts else None}
    if len(NECK_IDS):
        neck_now = loop[ARMOR[0]][phase][NECK_IDS]; qf = surfaces[ARMOR[0]][0]
        near = qf[np.sqrt(((qf[:, None, :] - neck_now[None, :, :]) ** 2).sum(2)).min(1) < .03]
        row['neck_rendered_min_clearance_mm'] = round(signed_clearance(btree, near) * 1000, 1)
        row['neck_centre'] = neck_now.mean(0).round(3).tolist()
    if STIRRUPS == 'rehang': row['stirrups'] = {s: dict(v) for s, v in stirrup_rows.items()}
    if RIG:
        # Rigid parts: simulated rigid vertices, and rendered (subdivided, thickened) surface points whose nearest
        # simulated vertex is rigid, tested inside the WHOLE horse body (legs included).
        rr = {}
        for n, ids in RIG.items():
            qs = loop[n][phase]; kd = KDTree(len(qs))
            for i, x in enumerate(qs): kd.insert(Vector(x), i)
            kd.balance(); isr = np.zeros(len(qs), bool); isr[ids] = True
            qf = surfaces[n][0]; near = np.array([isr[kd.find(Vector(x))[1]] for x in qf])
            v_hits, _ = body_hits(btree, legflag, qs[ids]); s_hits, _ = body_hits(btree, legflag, qf[near])
            rr[n.split('_')[1]] = {'rigid_vertices_inside': v_hits['leg']['vertices'] + v_hits['body']['vertices'],
                                   'rigid_vertices_max_depth_mm': max(v_hits['leg']['max_depth_mm'], v_hits['body']['max_depth_mm']),
                                   'rigid_rendered_points_inside': s_hits['leg']['vertices'] + s_hits['body']['vertices'],
                                   'rigid_rendered_max_depth_mm': max(s_hits['leg']['max_depth_mm'], s_hits['body']['max_depth_mm']),
                                   'rigid_min_clearance_mm': round(signed_clearance(btree, qs[ids]) * 1000, 1),
                                   # R51f lift-off gate: unsigned distance from each rigid vertex to the nearest horse surface
                                   'rigid_max_gap_mm': round(max(btree.find_nearest(Vector(x))[3] for x in qs[ids]) * 1000, 1)}
        row['rigid'] = rr
    checks.append(row)
    if phase < 32:
        trees = boot_trees()
        if boot_mesh_info is None: boot_mesh_info = {s: {k: v[k] for k in ('triangles', 'open_edges')} for s, v in trees.items()}
        boots.append({'phase': phase, **{n.split('_')[1]: boot_hits(trees, loop[n][phase]) for n in ARMOR}})
boot_total = {f'{a}_{s}': sum(b[a][s]['inside_vertices'] for b in boots) for a in ('R6', 'R7') for s in 'lr'}
boot_depth = {f'{a}_{s}': max([b[a][s]['max_depth_mm'] for b in boots], default=0.) for a in ('R6', 'R7') for s in 'lr'}
boot_per_phase = [sum(b[a][s]['inside_vertices'] for a in ('R6', 'R7') for s in 'lr') for b in boots]
worst_boot = int(np.argmax(boot_per_phase)) if boot_per_phase else 0
print('## boot penetration totals', boot_total, 'max depth mm', {k: round(v, 1) for k, v in boot_depth.items()},
      'per phase', boot_per_phase, 'worst', worst_boot, 'boot mesh', boot_mesh_info, flush=True)

# ---- R51b: verify the binding fix (dependencies now follow the galloping horse) ------------------------------------
binding_check = None
if FIX:
    m['pose'](8 * .8 / 32, 'riding', upper_t=UPPER_T)

    def ev(o):
        dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
        q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); e.to_mesh_clear(); return q
    col = next(x.target for x in by[ARMOR[0]].modifiers if x.type == 'SHRINKWRAP')
    drv = next(x.target for x in by['Cataphract_R15_Split_Front_Leather_Hem'].modifiers if x.type == 'SURFACE_DEFORM')
    sol = [x for x in by[ARMOR[0]].modifiers if x.type == 'SOLIDIFY']
    for x in sol: x.show_viewport = False
    r6 = ev(by[ARMOR[0]]); dq = ev(drv)
    for x in sol: x.show_viewport = True
    binding_check = {'phase': 8, 'barding_collider': col.name, 'collider_vs_horse_body_max_mm': float(np.abs(ev(col) - ev(horse_mesh)).max() * 1000),
                     'front_driver': drv.name, 'driver_vs_R6_without_solidify_max_mm': float(np.abs(dq - r6).max() * 1000) if dq.shape == r6.shape else None}
    print('## binding check', binding_check, flush=True)
after_open = opening(loop[ARMOR[0]])                          # (33, pairs) mm
before_open = opening(capture['r50_before_' + ARMOR[0]])      # (32, pairs) mm
widest = int(np.argmax(after_open[:32, 0]))                   # hem pair
metrics = {'slit_pairs': [list(map(int, ab)) for ab in PAIRS], 'slit_pair_count': len(PAIRS),
           'rest_gap_mm': float(opening(capture['cloth_' + ARMOR[0]][0])[0]),
           'after_hem_opening_mm_per_phase': after_open[:32, 0].round(1).tolist(),
           'after_max_opening_any_pair_mm_per_phase': after_open[:32].max(1).round(1).tolist(),
           'before_r50_hem_opening_mm_per_phase': before_open[:, 0].round(1).tolist(),
           'before_r50_max_opening_any_pair_mm': float(before_open.max()),
           'widest_phase_by_hem': widest, 'widest_hem_opening_mm': float(after_open[widest, 0]),
           'widest_any_pair_mm': float(after_open[:32].max()), 'widest_any_pair_phase': int(after_open[:32].max(1).argmax())}
total_contacts = sum(sum(c['armor_vs_leg_triangle_pairs'].values()) for c in checks)
leg_gate = [{'phase': c['phase'], 'triangle_pairs': sum(c['armor_vs_leg_triangle_pairs'].values()),
             'inside_leg_vertices': sum(v['leg']['vertices'] for v in c['rendered_inside_horse'].values()),
             'inside_leg_max_depth_mm': max(v['leg']['max_depth_mm'] for v in c['rendered_inside_horse'].values()),
             'inside_body_vertices': sum(v['body']['vertices'] for v in c['rendered_inside_horse'].values()),
             'inside_body_max_depth_mm': max(v['body']['max_depth_mm'] for v in c['rendered_inside_horse'].values())} for c in checks]
worst_leg = max(leg_gate, key=lambda r: (r['triangle_pairs'] + r['inside_leg_vertices'], r['inside_leg_max_depth_mm'])) if leg_gate else {'phase': 0}
rigid_gate = None
if RIG and checks:
    rigid_gate = {a: {'inside_vertex_phase_sum': sum(c['rigid'][a]['rigid_vertices_inside'] for c in checks),
                      'inside_rendered_point_phase_sum': sum(c['rigid'][a]['rigid_rendered_points_inside'] for c in checks),
                      'max_depth_mm': max(max(c['rigid'][a]['rigid_vertices_max_depth_mm'], c['rigid'][a]['rigid_rendered_max_depth_mm']) for c in checks),
                      'min_clearance_mm': min(c['rigid'][a]['rigid_min_clearance_mm'] for c in checks),
                      'max_gap_mm': max(c['rigid'][a]['rigid_max_gap_mm'] for c in checks),
                      'max_gap_mm_per_phase': [c['rigid'][a]['rigid_max_gap_mm'] for c in checks]} for a in ('R6', 'R7')}
    print('## rigid gate', 'PASS' if all(v['inside_vertex_phase_sum'] == 0 and v['inside_rendered_point_phase_sum'] == 0 for v in rigid_gate.values()) else 'FAIL',
          json.dumps(rigid_gate), flush=True)
leg_gate_pass = all(r['triangle_pairs'] == 0 and r['inside_leg_vertices'] == 0 for r in leg_gate)
print('## leg gate', 'PASS' if leg_gate_pass else 'FAIL', json.dumps(leg_gate), flush=True)
if len(NECK_IDS) and checks: print('## neck rendered min clearance mm per phase', [c['neck_rendered_min_clearance_mm'] for c in checks], flush=True)
if STIRRUPS == 'rehang': print('## stirrups', json.dumps(stirrup_rows), flush=True)
print('## leg contacts over 33 samples', total_contacts, 'widest phase', widest, 'hem opening mm', metrics['widest_hem_opening_mm'],
      'max any pair', metrics['widest_any_pair_mm'], flush=True)
report = {'variant': VARIANT, 'cache': CACHE, 'form': edge_info, 'old_trims_hidden': [o.name for o in OLD_TRIMS], 'material_bindings': material_bindings,
          'leg_vertices': len(leg_vertices), 'leg_triangles': len(leg_faces), 'checks': checks, 'total_leg_contacts': total_contacts,
          'opening': metrics, 'upper_t_for_checks': UPPER_T, 'bindings_fixed': bindings, 'binding_check': binding_check,
          'boot_mesh': boot_mesh_info, 'boot_inside_vertex_phase_sum': boot_total, 'boot_max_depth_mm': boot_depth,
          'boot_inside_per_phase': boot_per_phase, 'worst_boot_phase': worst_boot, 'boots': boots,
          'leg_gate': leg_gate, 'leg_gate_pass': leg_gate_pass, 'worst_leg_phase': worst_leg, 'stirrups': STIRRUPS,
          'rigid_gate': rigid_gate, 'frames': {}}
RECEIPT.write_text(json.dumps(report, indent=1))
if VERIFY: sys.exit(0)

# ---- renders --------------------------------------------------------------------------------------------------------
base.rs.setup_render(base.CFG, 8); base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for dev in prefs.devices: dev.use = dev.type == 'OPTIX'
scene.cycles.device = 'GPU'
cam = base.hc.gk.ensure_camera('Mameluke_R51_Barding')
front_c = capture['cloth_' + ARMOR[0]][0][A].mean(0)
VIEWS = {'game': (Vector((0, 0, 1.55)), (0, .866, -.5), 4.25), 'side': (Vector((0, 0, 1.55)), (-1, 0, -.12), 4.25),
         'front': (Vector((float(front_c[0]), float(front_c[1]), .95)), (-.35, .92, -.18), 2.2)}


def shoot(path, view, res=512):
    target, d, ortho = VIEWS[view]
    base.hc.gk.aim_camera(cam, target, Vector(d), ortho); path.parent.mkdir(parents=True, exist_ok=True)
    base.hc.gk.render_png(cam, path, (res, res)); report['frames'][str(path.relative_to(OUT)) if path.is_relative_to(OUT) else str(path)] = sha(path)


if 'shot' in MODES:
    state(True)
    for i in range(0, forward.COUNT, STEP):
        t = i / forward.FPS
        m['pose'](t, 'riding'); set_barding((t % .8) * 40)
        for view in ('game', 'side'): shoot(OUT / 'frames' / 'shot' / view / f'{i + 1:03d}.png', view)
        if i % 12 == 0: print('## shot', i + 1, flush=True)
if 'cycle' in MODES:
    state(True)
    for phase in range(32):
        m['pose'](phase * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(phase)
        for view in ('game', 'side', 'front'): shoot(OUT / 'frames' / 'cycle' / view / f'{phase:02d}.png', view)
        if phase % 8 == 0: print('## cycle', phase, flush=True)
if 'stills' in MODES:
    for label, after in (('before_r50', False), ('after_r51', True)):
        state(after); m['pose'](widest * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(widest)
        for view in ('game', 'side', 'front'): shoot(OUT / 'stills' / f'{label}_{view}_p{widest:02d}.png', view, 640)
if 'bootstill' in MODES and boot_per_phase[worst_boot] > 0:
    b = boots[worst_boot]; pts = []; sides = []
    for a, n in (('R6', ARMOR[0]), ('R7', ARMOR[1])):
        for s in 'lr':
            ids = b[a][s]['vertex_ids']; pts.extend(loop[n][worst_boot][ids].tolist()); sides.extend([s] * len(ids))
    c = np.array(pts).mean(0); s = max('lr', key=sides.count)
    # thigh_l is at +x: view the left boot from +x, the right boot from -x, slightly from the front.
    VIEWS['boot'] = (Vector(tuple(float(x) for x in c)), (-.9, .35, -.15) if s == 'l' else (.9, .35, -.15), 1.1)
    state(True); m['pose'](worst_boot * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(worst_boot)
    shoot(OUT / 'stills' / f'boot_closeup_p{worst_boot:02d}_{s}.png', 'boot', 640)
    report['boot_closeup'] = {'phase': worst_boot, 'side': s, 'target': c.round(3).tolist()}
def legcam():
    # The camera of the 'before' leg still (cache=raw, modes=legstill, tag=legstill) is reused for the 'after' one.
    src = HERE / 'review_receipt_raw_unclosed_legstill.json'
    if CACHE != 'raw' and src.exists(): return json.loads(src.read_text())['legcam']
    c = checks[worst_leg['phase']]; tgt = c['leg_contact_centroid'] or [0., 0., .9]
    return {'phase': worst_leg['phase'], 'target': tgt, 'direction': [-1, .25, -.15] if tgt[0] > 0 else [1, .25, -.15], 'ortho': 1.2}


if 'legstill' in MODES:
    cam_spec = legcam(); report['legcam'] = cam_spec
    VIEWS['leg'] = (Vector(cam_spec['target']), tuple(cam_spec['direction']), cam_spec['ortho'])
    state(True); m['pose'](cam_spec['phase'] * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(cam_spec['phase'])
    shoot(OUT / 'stills' / f"{'before_r51' if CACHE == 'raw' else 'after_' + CACHE}_leg_p{cam_spec['phase']:02d}.png", 'leg', 640)
if 'closeups' in MODES:
    state(True)
    if len(NECK_IDS):
        ph = int(np.argmin([c['neck_rendered_min_clearance_mm'] for c in checks[:32]])); c = checks[ph]
        VIEWS['neck_side'] = (Vector(c['neck_centre']), (-1, .1, -.25), .9); VIEWS['neck_front'] = (Vector(c['neck_centre']), (-.45, .85, -.3), .9)
        m['pose'](ph * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(ph)
        for v in ('neck_side', 'neck_front'): shoot(OUT / 'stills' / f'{v}_p{ph:02d}.png', v, 640)
        report['neck_closeup_phase'] = ph
    m['pose'](0., 'riding', upper_t=UPPER_T); set_barding(0)
    for s, d in (('l', (-1, .2, -.1)), ('r', (1, .2, -.1))):
        VIEWS['foot_' + s] = (rig.matrix_world @ rig.pose.bones['ball_' + s].head + Vector((0, 0, .12)), d, .8)
        shoot(OUT / 'stills' / f'foot_stirrup_{s}_p00.png', 'foot_' + s, 640)
# ---- R51h: identify and rig the resting tail pieces ---------------------------------------------------------------
TAIL_NAMES = ['Cataphract_R13_Upper_Tail_Lamellar_Closure', 'Cataphract_R13_Arched_Tail_Opening_Leather', 'Cataphract_R12_Leather_Tail_Parting_Edges']
RPH = int(ARGS.get('rump_phase', '25'))
if 'rumpobjects' in MODES:
    # (1) which piece fills the creased right-rear rump (x < -0.05, y 0.35-0.80, z 0.95-1.45) at the review phase
    state(True); m['pose'](RPH * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(RPH)
    counts = {}
    for nm in TAIL_NAMES:
        q = surface(by[nm])[0]
        counts[nm] = int(((q[:, 0] < -.05) & (q[:, 1] > .35) & (q[:, 1] < .8) & (q[:, 2] > .95) & (q[:, 2] < 1.45)).sum())
    q = surface(garments[ARMOR[1]])[0]
    counts['R7 (R51f physics hind, rendered)'] = int(((q[:, 0] < -.05) & (q[:, 1] > .35) & (q[:, 1] < .8) & (q[:, 2] > .95) & (q[:, 2] < 1.45)).sum())
    report['rump_region_vertex_counts'] = counts; print('## rump right-rear region vertex counts', json.dumps(counts), flush=True)
    cols = {TAIL_NAMES[0]: (.9, .1, .8), TAIL_NAMES[1]: (.1, .85, .9), TAIL_NAMES[2]: (.2, .9, .2)}; saved = {}
    for nm, rgb in cols.items():
        ob = by[nm]; mt = bpy.data.materials.new('R51h_' + nm[-12:]); mt.use_nodes = True; bs = mt.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value = (*rgb, 1); bs.inputs['Emission Color'].default_value = (*rgb, 1); bs.inputs['Emission Strength'].default_value = .6
        saved[nm] = [(s.link, s.material) for s in ob.material_slots]
        for s in ob.material_slots: s.link = 'OBJECT'; s.material = mt
    VIEWS['rump'] = (Vector((0., .55, 1.15)), (-.55, -.7, -.45), 1.3)
    shoot(OUT / 'stills' / f'rump_objects_r51f_p{RPH:02d}.png', 'rump', 640)
    for nm, sl in saved.items():
        for s, (lk, mt) in zip(by[nm].material_slots, sl): s.link = lk; s.material = mt
if 'tailrig' in MODES:
    # (2) the R51f resting treatment for exactly these pieces: rigid_barding rig to the galloping body (legs excluded),
    # rest tangent capped 15 mm; each vertex keeps its own rest offset as a constant (>= 32 mm) so the pieces stay on R7.
    import rigid_partition as rp
    hw = np.load(W / 'horse_weights.npz')
    # tail_exclude=lower (R51i): bind to the body minus the lower legs only (as the R51i hind), else legs (R51h)
    legs = (hw['lower_leg'] > .5) if ARGS.get('tail_exclude') == 'lower' else (hw['lower_leg'] + hw['upper_leg']) > .5
    bfaces = json.loads((W / 'capture_topology.json').read_text())['collider_faces']['Horse']; bph = capture['collider_Horse']
    m['pose'](0., 'riding', upper_t=UPPER_T); bpy.context.view_layer.update(); tail_report = {}
    for nm in TAIL_NAMES:
        ob = by[nm]; sol = [x for x in ob.modifiers if x.type == 'SOLIDIFY']; vis = [(x, x.show_viewport) for x in sol]
        for x in sol: x.show_viewport = False
        dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg); me.transform(e.matrix_world)
        for x, v in vis: x.show_viewport = v
        ref = np.array([list(v.co) for v in me.vertices])
        if nm == 'Cataphract_R12_Leather_Tail_Parting_Edges' and ARGS.get('tail_r12') == 'r7surface':
            # R51j: the R12 leather lines R7's tail parting edges; bind it to the (cloth) R7 surface so it hangs with it.
            R7q = loop[ARMOR[1]]; r7t = np.array([tuple(x.vertices) for x in garments[ARMOR[1]].data.loop_triangles]) if garments[ARMOR[1]].data.loop_triangles else None
            if r7t is None: garments[ARMOR[1]].data.calc_loop_triangles(); r7t = np.array([tuple(x.vertices) for x in garments[ARMOR[1]].data.loop_triangles])
            tt, bw, pp, dd = rp.closest_on_triangles(ref, R7q[0], r7t)
            N0 = rp.vertex_normals(R7q[0], r7t); n0 = (bw[:, :, None] * N0[r7t[tt]]).sum(1); n0 /= np.linalg.norm(n0, axis=1, keepdims=True)
            offs = ((ref - pp) * n0).sum(1); TP = np.zeros((32, len(ref), 3))
            for k in range(32):
                Nk = rp.vertex_normals(R7q[k], r7t); nk = (bw[:, :, None] * Nk[r7t[tt]]).sum(1); nk /= np.linalg.norm(nk, axis=1, keepdims=True)
                TP[k] = (bw[:, :, None] * R7q[k][r7t[tt]]).sum(1) + offs[:, None] * nk
            cp = bpy.data.objects.new(nm + '_R51j_OnR7', me); scene.collection.objects.link(cp)
            for i, s in enumerate(ob.material_slots):
                if i < len(cp.material_slots): cp.material_slots[i].link = 'DATA'; cp.material_slots[i].material = s.material
            for x in sol:
                so = cp.modifiers.new(x.name, 'SOLIDIFY'); so.thickness = x.thickness; so.offset = x.offset; so.use_rim = x.use_rim; so.use_even_offset = x.use_even_offset
            inside = [int((rp.signed_depths(TP[k], bph[k], bfaces) < 0).sum()) for k in range(32)]
            tail_report[nm] = {'vertices': len(ref), 'mode': 'bound to the R7 surface', 'offset_from_R7_mm': [float(offs.min() * 1000), float(offs.max() * 1000)], 'inside_per_phase_after': inside}
            TAIL[nm] = (cp, TP); m['extra_hidden'].add(ob); cp.hide_render = False
            print('## tail bind', nm, 'inside after max', max(inside), flush=True)
            continue
        sd = rp.signed_depths(ref, bph[0], bfaces, legs)
        extra = np.maximum(sd - .032, 0.)
        r = rp.rigid_barding(ref, bph, bfaces, legs, 0, .032, 10., None, np.ones(len(ref), bool), keep_tangent=.015, extra_offset=extra)
        TP = r['positions']; cp = bpy.data.objects.new(nm + '_R51h_Rigged', me); scene.collection.objects.link(cp)
        for i, s in enumerate(ob.material_slots):
            if i < len(cp.material_slots): cp.material_slots[i].link = 'DATA'; cp.material_slots[i].material = s.material
        for x in sol:
            so = cp.modifiers.new(x.name, 'SOLIDIFY'); so.thickness = x.thickness; so.offset = x.offset; so.use_rim = x.use_rim; so.use_even_offset = x.use_even_offset
        inside = [int((rp.signed_depths(TP[k], bph[k], bfaces) < 0).sum()) for k in range(32)]
        tail_report[nm] = {'vertices': len(ref), 'rest_inside_vertices': int((sd < 0).sum()), 'rest_offset_mm': [float(sd.min() * 1000), float(sd.max() * 1000)],
                           'inside_per_phase_after': inside}
        TAIL[nm] = (cp, TP); m['extra_hidden'].add(ob); cp.hide_render = False
        print('## tail rig', nm, json.dumps({k: v for k, v in tail_report[nm].items() if k != 'inside_per_phase_after'}), 'inside after max', max(inside), flush=True)
    report['tail_rig'] = tail_report
    _state0 = state


    def state(after):                                            # keep the rigged tail copies in the 'after' state
        _state0(after)
        for nm, (cp, _) in TAIL.items(): cp.hide_render = not after
        if after: m['extra_hidden'].update(by[nm] for nm in TAIL); m['enforce']()
    state(True)
    for v, d in (('rump', (Vector((0., .55, 1.15)), (-.55, -.7, -.45), 1.3)), ('side', VIEWS['side'])):
        VIEWS[v] = d; m['pose'](RPH * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(RPH)
        shoot(OUT / 'stills' / f'{v}_{ARGS.get("tag", "r51h")}_p{RPH:02d}.png', v, 640)
    if 'shotrig' in MODES:                                       # riding shot with the rigged tail pieces (R51i)
        for i in range(0, forward.COUNT, STEP):
            tt = i / forward.FPS; m['pose'](tt, 'riding'); set_barding((tt % .8) * 40)
            for view in ('game', 'side'): shoot(OUT / 'frames' / 'shot' / view / f'{i + 1:03d}.png', view)
            if i % 12 == 0: print('## shot', i + 1, flush=True)

# ---- R51d: colour-coded partition still, and tail-root / cantle close-ups ----------------------------------------
SHELL = {'tailroot': ((.035, .54, 1.14), 23), 'cantle': ((.045, .13, 1.31), 17)}     # R51c fitted-shell dips (phase)
if 'shellstill' in MODES:
    state(True)
    for name, (tgt, ph) in SHELL.items():
        VIEWS['shell_' + name] = (Vector(tgt), (-.8, .1, -.6), .7)
        m['pose'](ph * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(ph)
        shoot(OUT / 'stills' / f'shell_{name}_p{ph:02d}.png', 'shell_' + name, 640)
if 'rumpstill' in MODES:
    # Rear three-quarter close-up of the rump (R51f). Worst R51e phase for the flying rump curtain: 25 (105 mm off).
    ph = int(ARGS.get('rump_phase', '25')); state(True)
    VIEWS['rump'] = (Vector((0., .55, 1.15)), (-.55, -.7, -.45), 1.3)
    m['pose'](ph * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(ph)
    shoot(OUT / 'stills' / f'rump_rear_quarter_p{ph:02d}.png', 'rump', 640)
if ('partition' in MODES or 'rumppartition' in MODES) and RIG:
    PPH = int(ARGS.get('rump_phase', '25')) if 'rumppartition' in MODES else 0
    state(True); m['pose'](PPH * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(PPH)
    mats = {}
    for key, rgb in (('rigid', (.95, .62, .05)), ('hanging', (.05, .35, .95))):
        mt = bpy.data.materials.new('R51d_' + key); mt.use_nodes = True; bs = mt.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value = (*rgb, 1); bs.inputs['Roughness'].default_value = .5
        bs.inputs['Emission Color'].default_value = (*rgb, 1); bs.inputs['Emission Strength'].default_value = .6; mats[key] = mt
    saved = {}
    for n, ob in garments.items():
        saved[n] = ([s.material for s in ob.material_slots], [pl.material_index for pl in ob.data.polygons])
        isr = np.zeros(len(ob.data.vertices), bool); isr[RIG[n]] = True
        ob.data.materials.clear(); ob.data.materials.append(mats['rigid']); ob.data.materials.append(mats['hanging'])
        for pl in ob.data.polygons: pl.material_index = 0 if all(isr[i] for i in pl.vertices) else 1
    for trim, _ in edges.values(): trim.hide_render = True
    VIEWS['quarter_high'] = (Vector((0, -.1, 1.1)), (-.6, .55, -.58), 3.0)
    if 'rumppartition' in MODES:
        VIEWS['rump'] = (Vector((0., .55, 1.15)), (-.55, -.7, -.45), 1.3)
        shoot(W / 'review_r51g' / 'stills' / f'partition_rump_rear_quarter_{CACHE}_p{PPH:02d}.png', 'rump', 640)
    else:
        for v in ('side', 'quarter_high', 'game'): shoot(OUT / 'stills' / f'partition_{v}_p00.png', v, 640)
    for n, ob in garments.items():
        ob.data.materials.clear()
        for mt in saved[n][0]: ob.data.materials.append(mt)
        for pl, mi in zip(ob.data.polygons, saved[n][1]): pl.material_index = mi
    for i, (src_name, ob) in enumerate(garments.items()):
        for k, slot in enumerate(by[src_name].material_slots): ob.material_slots[k].link = 'DATA'; ob.material_slots[k].material = slot.material
state(False)
assert sha(ms.MAM) == ms.MAM_SHA
RECEIPT.write_text(json.dumps(report, indent=1))
print('## done', len(report['frames']), 'images', flush=True)
