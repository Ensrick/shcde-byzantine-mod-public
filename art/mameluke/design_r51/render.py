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

settings = json.loads((HERE / 'physics_settings.json').read_text())
# cache=loop (default): the closed loop, hash-checked against loop_closure.json.
# cache=raw : the last 33 native samples WITHOUT seam closure (review evidence when the closure gate refuses);
#             outputs go to review_raw_unclosed/ and sample 32 != sample 0 (visible jump at each 0.8 s wrap).
CACHE = ARGS.get('cache', 'loop')
if CACHE == 'raw':
    loop = np.load(W / 'native_physics_raw.npz'); OUT = W / 'review_raw_unclosed'; RECEIPT = HERE / 'review_receipt_raw_unclosed.json'
else:
    closure = json.loads((HERE / 'loop_closure.json').read_text())
    assert sha(W / 'native_physics_raw.npz') == closure['native_sha256'] and sha(W / 'native_physics_loop.npz') == closure['loop_sha256'], 'Stale loop cache'
    loop = np.load(W / 'native_physics_loop.npz'); OUT = W; RECEIPT = HERE / 'review_receipt.json'
capture = np.load(W / 'capture.npz')
receipt = json.loads((HERE / 'capture_receipt.json').read_text())
UPPER_T = float(receipt['upper'].split('(s, ')[1].split(')')[0])

m = ms.build(VARIANT)
by, scene, rig, horse = m['by_name'], bpy.context.scene, m['rig'], m['horse']
forward, base = m['forward'], m['base']

names = [settings['garments'][n]['output_object'] for n in ARMOR]
with bpy.data.libraries.load(str(W / 'Native_Physics_Baked_R51.blend'), link=False) as (src, dst):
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
    for ob in garments.values(): ob.hide_render = not after
    for trim, _ in edges.values(): trim.hide_render = not after
    m['enforce']()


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


# ---- checks over the 33 loop samples (R53 render.py --verify-only) -------------------------------------------------
state(True)
checks = []
for phase in range(33):
    m['pose'](phase * .8 / 32, 'riding', upper_t=UPPER_T); set_barding(phase)
    legs = leg_tree()
    overlaps = {n: len(mesh_tree(ob).overlap(legs)) for n, ob in garments.items()}
    checks.append({'phase': phase, 'armor_vs_leg_triangle_pairs': overlaps})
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
print('## leg contacts over 33 samples', total_contacts, 'widest phase', widest, 'hem opening mm', metrics['widest_hem_opening_mm'],
      'max any pair', metrics['widest_any_pair_mm'], flush=True)
report = {'variant': VARIANT, 'cache': CACHE, 'form': edge_info, 'old_trims_hidden': [o.name for o in OLD_TRIMS], 'material_bindings': material_bindings,
          'leg_vertices': len(leg_vertices), 'leg_triangles': len(leg_faces), 'checks': checks, 'total_leg_contacts': total_contacts,
          'opening': metrics, 'upper_t_for_checks': UPPER_T, 'frames': {}}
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
    base.hc.gk.render_png(cam, path, (res, res)); report['frames'][str(path.relative_to(OUT))] = sha(path)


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
state(False)
assert sha(ms.MAM) == ms.MAM_SHA
RECEIPT.write_text(json.dumps(report, indent=1))
print('## done', len(report['frames']), 'images', flush=True)
