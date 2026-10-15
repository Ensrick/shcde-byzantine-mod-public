"""Coarse rigid arrow-angle selection; the complete saved contact gate remains mandatory."""
import bpy, sys, math, json
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
require_sources()
failed = O / 'failures/arrow_axe_settle'
p = json.loads((failed / 'manifest.json').read_text())
assert sha(failed / 'candidate.blend') == p['candidate_sha256']
assert not (O / 'candidate_r2.blend').exists()
bpy.ops.wm.open_mainfile(filepath=str(failed / 'candidate.blend'), load_ui=False)
sc = bpy.context.scene
bpy.data.objects[TURN].rotation_euler.z = 0
shaft = bpy.data.objects[ARROWS[0]]
sc.frame_set(2)
bpy.context.view_layer.update()
original_basis = shaft.matrix_basis.copy()

def shape(v, t):
    assert len(v) and len(t)
    return {'v': v, 't': t, 'lo': v.min(0), 'hi': v.max(0), 'tree': None}

def surface(obj):
    e = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3)
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get('vertices', t)
    t = t.reshape(-1, 3)
    mw = np.array(e.matrix_world)
    e.to_mesh_clear()
    return shape(v @ mw[:3, :3].T + mw[:3, 3], t)

def hit(a, b):
    if np.any(a['hi'] < b['lo']) or np.any(b['hi'] < a['lo']):
        return 0
    for item in [a, b]:
        if item['tree'] is None:
            item['tree'] = BVHTree.FromPolygons(item['v'].tolist(), item['t'].tolist(), all_triangles=True)
    return len(a['tree'].overlap(b['tree']))

inv = np.array(shaft.matrix_world.inverted())
local = []
for name in ARROWS:
    q = surface(bpy.data.objects[name])
    v = q['v'] @ inv[:3, :3].T + inv[:3, 3]
    local.append((name, v, q['t']))
solid = [AXE, BOARD, 'Male_Peasant_Arms', 'CC0_Head_Only', 'Varangian_Helmet_Steel',
         'Varangian_Helmet_Silver', 'Varangian_Helmet_Gold', 'Varangian_Helmet_Mail', 'Varangian_Helmet_Coif']
solid += sorted(o.name for o in sc.objects if o.name.startswith('Left shield |'))
outer = [CAPE, 'Varangian_Armour_Torso', 'Varangian_Armour_BG', 'Varangian_Armour_Throat',
         'Chest clasp disk', 'Chest clasp inset', 'Chest clasp boss']
cache = {}

def frame(f):
    if f not in cache:
        sc.frame_set(int(f), subframe=f % 1)
        bpy.context.view_layer.update()
        cache[f] = (np.array(shaft.matrix_world), {n: surface(bpy.data.objects[n]) for n in solid + outer})
    return cache[f]

def issues(delta, f):
    native, bank = frame(f)
    mw = native @ np.array(delta)
    found = []
    for name, vertices, triangles in local:
        points = vertices @ mw[:3, :3].T + mw[:3, 3]
        q = shape(points, triangles)
        if q['lo'][2] < .001:
            found.append({'frame': f, 'arrow': name, 'floor_z': float(q['lo'][2])})
        exposed = vertices.copy()
        if name == ARROWS[0]:
            exposed[:, 2] = np.maximum(exposed[:, 2], .05)
        out = shape(exposed @ mw[:3, :3].T + mw[:3, 3], triangles)
        for target in solid + outer:
            pairs = hit(q if target in solid else out, bank[target])
            if pairs:
                found.append({'frame': f, 'arrow': name, 'target': target, 'pairs': pairs})
    return found

red = issues(Matrix.Identity(4), 63.5)
assert any(x.get('target') == AXE for x in red), red
write('fit_baseline_red.json', {'failed_candidate_sha256': p['candidate_sha256'], 'actual_contacts': red})
trials = []
for rx in [0, -2, 2, -4, 4, -6, 6, -8, 8]:
    for ry in [0, -2, 2, -4, 4, -6, 6, -8, 8]:
        for rz in [0, -15, 15, -30, 30, -45, 45, 60]:
            if rx == ry == rz == 0:
                continue
            trials.append((abs(rx) + abs(ry) + abs(rz) / 10, rx, ry, rz))
trials.sort()
coarse = [162, 63.5, 80, 100, 54, 45, 31, 20, 2] + list(range(2, 163, 12))
results = []
winner = None
for _, rx, ry, rz in trials:
    delta = Matrix.Rotation(math.radians(rx), 4, 'X') @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Rotation(math.radians(rz), 4, 'Z')
    bad = []
    for f in coarse:
        bad = issues(delta, f)
        if bad:
            break
    results.append({'degrees_xyz': [rx, ry, rz], 'first_issues': bad[:5]})
    write('fit_search.json', {'trials': results, 'clear': not bad})
    print('RIGID_ARROW_TRIAL', rx, ry, rz, 'clear' if not bad else bad[0], flush=True)
    if not bad:
        winner = (delta, [rx, ry, rz])
        break
assert winner, 'No bounded rigid arrow angle clears; retain failed candidates before expanding scope'
delta, angles = winner
sc.frame_set(2)
shaft.matrix_basis = original_basis @ delta
bpy.context.view_layer.update()
sc.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(O / 'candidate_r2.blend'), compress=True)
new = dict(p, candidate='candidate_r2.blend', candidate_sha256=sha(O / 'candidate_r2.blend'),
           arrow_fit_delta=mat(delta), arrow_fit_degrees_xyz=angles,
           arrow_fit_scope='Rigid arrow-only rotation about the original chest entry; original geometry, body/hands/cloth/shield/axe tracks unchanged. Coarse actual equipped/floor search; mandatory independent saved321 half-frame check follows.')
write('manifest.json', new)
print('RIGID_ARROW_FIT_SAVED', angles, flush=True)
