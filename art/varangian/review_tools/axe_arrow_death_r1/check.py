"""Exact saved fall preservation and actual arrow contacts on the equipped model."""
import bpy, sys, math, json, hashlib, array, importlib.util
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
from arrow_math import declared_arrow_matrix
require_sources()
manifest = read('manifest.json')
C = O / manifest['candidate']
assert sha(C) == manifest['candidate_sha256']

def normalized(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    bpy.data.objects[TURN].rotation_euler.z = 0
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def curves():
    return {a.name: digest([(fc.data_path, fc.array_index,
                            [(list(k.co), list(k.handle_left), list(k.handle_right), k.interpolation)
                             for k in fc.keyframe_points]) for fc in a.fcurves])
            for a in bpy.data.actions}

def arrow_geometry():
    return {n: digest({'vertices': [list(v.co) for v in bpy.data.objects[n].data.vertices],
                       'faces': [list(p.vertices) for p in bpy.data.objects[n].data.polygons],
                       'uv': {uv.name: [list(x.uv) for x in uv.data]
                              for uv in bpy.data.objects[n].data.uv_layers}}) for n in ARROWS}

def fingerprint():
    rig = bpy.data.objects[RIG]
    h = hashlib.sha256()
    for matrix in [rig.matrix_world] + [b.matrix for b in rig.pose.bones]:
        h.update(array.array('f', [v for row in matrix for v in row]).tobytes())
    selected = [AXE, BOARD, CAPE, 'Male_Peasant_Arms'] + sorted(
        o.name for o in bpy.context.scene.objects if o.name.startswith('Left shield |'))
    dg = bpy.context.evaluated_depsgraph_get()
    for n in selected:
        o = bpy.data.objects[n].evaluated_get(dg)
        h.update(n.encode())
        h.update(array.array('f', [v for row in o.matrix_world for v in row]).tobytes())
        me = o.to_mesh()
        values = array.array('f', [0]) * (len(me.vertices) * 3)
        me.vertices.foreach_get('co', values)
        h.update(values.tobytes())
        o.to_mesh_clear()
    return h.hexdigest()

normalized(SOURCE)
source_arrow_geometry = arrow_geometry()
normalized(BASE)
original_curves = curves()
cache = O / 'failures/arrow_axe_settle/protected_pose_hashes.json'
if cache.exists():
    saved = json.loads(cache.read_text())
    assert saved['base_sha256'] == sha(BASE) and len(saved['half_frames']) == 325
    hashes = saved['half_frames']
else:
    hashes = []
    for i in range(325):
        bpy.context.scene.frame_set(i // 2, subframe=(i % 2) / 2)
        bpy.context.view_layer.update()
        hashes.append(fingerprint())
write('protected_pose_hashes.json', {'base_sha256': sha(BASE), 'half_frames': hashes})

normalized(C)
asset_cache = O / 'failures/singular_preimpact_matrix/asset_checks.json'
if asset_cache.exists():
    cached = json.loads(asset_cache.read_text())
    assert cached['candidate_sha256'] == sha(C)
    assert not cached['issues'] and not cached['original_action_issues']
    assert cached['original_arrow_geometry_preserved']
    cached['reused_verified_same_candidate_asset_report'] = asset_cache.relative_to(O).as_posix()
    write('asset_checks.json', cached)
else:
    spec = importlib.util.spec_from_file_location('preservation', R / 'art/reference_workflow/checks/compare_preservation.py')
    preservation = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(preservation)
    assets, unsupported = preservation.snapshot(RIG)
    baseline = read('protected_assets_hashes.json')
    asset_issues = []
    if arrow_geometry() != source_arrow_geometry:
        asset_issues.append(['arrow_geometry', 'Original source vertices/faces/UV changed'])
    for section in ['meshes', 'materials', 'images', 'object_hierarchy']:
        for name, expected in baseline[section].items():
            if name.startswith('Overnight melee'):
                continue
            if name not in assets[section] or digest(assets[section][name]) != expected:
                asset_issues.append([section, name])
    if digest(assets['rig']) != baseline['rig']:
        asset_issues.append(['rig', RIG])
    del assets
    current_curves = curves()
    curve_issues = [n for n, v in original_curves.items() if current_curves.get(n) != v]
    write('asset_checks.json', {'candidate_sha256': sha(C), 'issues': asset_issues,
                               'original_arrow_geometry_preserved': arrow_geometry() == source_arrow_geometry,
                               'original_action_issues': curve_issues,
                               'original_action_count': len(original_curves), 'unsupported': unsupported})
    assert not asset_issues and not curve_issues, (asset_issues, curve_issues)

def shape(v, t):
    assert len(v) and len(t)
    return {'v': v, 't': t, 'lo': v.min(0), 'hi': v.max(0), 'tree': None}

def surface(obj, exterior=False):
    e = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3)
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get('vertices', t)
    t = t.reshape(-1, 3)
    e.to_mesh_clear()
    if exterior:
        v[:, 2] = np.maximum(v[:, 2], .05)
    m = np.array(e.matrix_world)
    return shape(v @ m[:3, :3].T + m[:3, 3], t)

def tree(item):
    if item['tree'] is None:
        item['tree'] = BVHTree.FromPolygons(item['v'].tolist(), item['t'].tolist(), all_triangles=True)
    return item['tree']

def overlap(a, b):
    if np.any(a['hi'] < b['lo']) or np.any(b['hi'] < a['lo']):
        return 0
    return len(tree(a).overlap(tree(b)))

solid_names = [AXE, BOARD, 'Male_Peasant_Arms', 'CC0_Head_Only',
               'Varangian_Helmet_Steel', 'Varangian_Helmet_Silver', 'Varangian_Helmet_Gold',
               'Varangian_Helmet_Mail', 'Varangian_Helmet_Coif']
solid_names += sorted(o.name for o in bpy.context.scene.objects if o.name.startswith('Left shield |'))
exterior_names = [CAPE, 'Varangian_Armour_Torso', 'Varangian_Armour_BG', 'Varangian_Armour_Throat',
                  'Chest clasp disk', 'Chest clasp inset', 'Chest clasp boss']
source = np.load(O / 'source_samples.npz')
source_arrows = source['arrows']
fit_delta = Matrix(manifest.get('arrow_fit_delta', mat(Matrix.Identity(4))))
source_error = 0
raw_arrow_delta = 0
preservation_issues = []
contacts = []
entries = []
floor_min = 1e9
bounds = {n: [1e9, -1e9, 1e9, -1e9] for n in ['game', 'quarter', 'side']}
views = [('game', 45, 30), ('quarter', 45, 12), ('side', 90, 10)]
visibility = []
for i in range(325):
    f = i / 2
    sc = bpy.context.scene
    sc.frame_set(i // 2, subframe=(i % 2) / 2)
    bpy.context.view_layer.update()
    if fingerprint() != hashes[i]:
        preservation_issues.append(f)
    for k, name in enumerate(ARROWS):
        expected = declared_arrow_matrix(source_arrows, i, k, fit_delta)
        source_error = max(source_error, error(bpy.data.objects[name].matrix_world, expected))
        raw_arrow_delta = max(raw_arrow_delta, error(bpy.data.objects[name].matrix_world, Matrix(source_arrows[i, k])))
    if i >= 4:
        bank = {n: surface(bpy.data.objects[n]) for n in solid_names + exterior_names}
        origin = bpy.data.objects[ARROWS[0]].matrix_world @ Vector((0, 0, 0))
        nearest = tree(bank['Varangian_Armour_Torso']).find_nearest(origin)
        assert nearest[0] is not None
        entries.append(float(nearest[3]))
        for name in ARROWS:
            full = surface(bpy.data.objects[name])
            floor_min = min(floor_min, float(full['lo'][2]))
            if full['lo'][2] < .001:
                contacts.append({'frame': f, 'arrow': name, 'floor_z': float(full['lo'][2])})
            exterior = surface(bpy.data.objects[name], exterior=True) if name == ARROWS[0] else full
            for target in solid_names + exterior_names:
                pairs = overlap(full if target in solid_names else exterior, bank[target])
                if pairs:
                    contacts.append({'frame': f, 'arrow': name, 'target': target, 'triangle_pairs': pairs})
    assert not any(o.name.startswith('Overnight melee') for o in sc.objects)
    visibility.append({'frame': f, 'arrow_hide_render': [bpy.data.objects[n].hide_render for n in ARROWS]})
    if i % 2 == 0:
        points = []
        for obj in sc.objects:
            if obj.type != 'MESH' or obj.hide_render or obj.name == 'Ground':
                continue
            e = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            if len(e.data.vertices):
                points.extend(e.matrix_world @ Vector(v) for v in e.bound_box)
        for view, yaw, elev in views:
            rot = Matrix.Rotation(math.radians(yaw), 3, 'Z')
            up = Vector((0, math.sin(math.radians(elev)), math.cos(math.radians(elev))))
            v = bounds[view]
            for point in points:
                q = rot @ point
                xx, yy = q.x, q.dot(up)
                v[0], v[1] = min(v[0], xx), max(v[1], xx)
                v[2], v[3] = min(v[2], yy), max(v[3], yy)
    if i % 40 == 0:
        print('AXE_ARROW_NATIVE_CHECK', f, len(contacts), flush=True)
        write('check_progress.json', {'frame': f, 'contacts': len(contacts)})
framing = {}
for name, yaw, elev in views:
    lo, hi, bottom, top = bounds[name]
    up = Vector((0, math.sin(math.radians(elev)), math.cos(math.radians(elev))))
    framing[name] = {'focus': list(Vector(((lo + hi) / 2, 0, 0)) + up * ((bottom + top) / 2)),
                     'ortho_scale': max(2.9, top - bottom + .2, hi - lo + .2),
                     'angle': yaw, 'elevation': elev}
scale = max(x['ortho_scale'] for x in framing.values())
for cam in framing.values():
    cam['ortho_scale'] = scale
hard = []
if any(any(v['arrow_hide_render']) for v in visibility if v['frame'] >= 2):
    hard.append('Arrow hidden after impact')
if preservation_issues:
    hard.append('Protected fall/normal hands/props/cloth replay changed')
if source_error > 3e-6:
    hard.append('Arrow differs from declared rigid source fit')
if contacts:
    hard.append('Arrow equipped/cloth/floor surface crossing')
if max(entries) >= .03:
    hard.append('Arrow entry detached from torso')
write('native_checks.json', {'candidate_sha256': sha(C), 'body_half_frame_samples': 325,
                            'protected_pose_mismatch_frames': preservation_issues,
                            'declared_arrow_world_error': source_error,
                            'source_arrow_world_matrix_delta': raw_arrow_delta,
                            'arrow_fit_degrees_xyz': manifest.get('arrow_fit_degrees_xyz', [0, 0, 0]),
                            'arrow_contact_samples': 321, 'actual_targets': solid_names + exterior_names,
                            'contacts': contacts, 'minimum_arrow_z': floor_min,
                            'maximum_entry_surface_distance': max(entries), 'framing': framing,
                            'arrow_visibility': visibility, 'hard_failures': hard,
                            'ready_for_visual': not hard,
                            'limits': ['Actual surface crossing and nearest entry distance, not penetration depth, containment or continuous-time certification.',
                                       'Shaft exterior starts50mm beyond the intentional chest entry; full feathers and all selected gear/arm/head contacts checked.',
                                       'Existing body/connected cloak/hand/board/axe motion replayed exactly; no new body physics, muscular finger release or independent review.',
                                       'Fast board landing roll and30mm board/40mm axe artist clearance fits inherited from the author-approved axe fall.',
                                       'Original source garment/body contact, boot/floor and transition fitting remain outside this arrow-specific acceptance.',
                                       'Two source generated/unpacked petal image pixel buffers are not hashed by the preservation snapshot; visual appearance must be inspected.',
                                       'Author review pending; no sprite/export/install/runtime/game acceptance.']})
assert not hard, (hard, contacts[:8], preservation_issues[:5], source_error)
print('AXE_ARROW_CHECK_READY', floor_min, source_error, flush=True)
