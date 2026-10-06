"""R86 walk audit on the saved LOCAL scene: sampled cloth contacts and raw cape self-overlaps.

Every second frame of the review cycle. Triangle-pair counts (BVH overlap), not penetration depth;
sampled, not continuous. Rendered cape = cloth + 2 mm thickness; raw = cloth surface only.
"""
import bpy, sys, json, hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
ROOT = Path(__file__).resolve().parents[4]; OUT = Path(bpy.data.filepath).parent
rep = json.loads((OUT / 'receipt.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() == rep['candidate_sha256']
sys.path.insert(0, str(ROOT / 'art/icon_bearer')); import ib_common as ib
sc = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; ib.b1.ac.play(rig, bpy.data.actions[rep['action']])
names = {r['object'] for r in rep['native_cloths']}
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type == 'CLOTH': m.show_viewport = o.name in names; m.show_render = m.show_viewport
def tris(o):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    co = np.array([tuple(ev.matrix_world @ v.co) for v in me.vertices]); t = np.array([tuple(x.vertices) for x in me.loop_triangles], dtype=int)
    ev.to_mesh_clear(); return co, t
def pairs(a, b):
    ca, ta = a; cb, tb = b
    if not len(ta) or not len(tb): return 0
    return len(BVHTree.FromPolygons(ca.tolist(), ta.tolist(), all_triangles=True).overlap(BVHTree.FromPolygons(cb.tolist(), tb.tolist(), all_triangles=True)))
def self_pairs(a):
    co, t = a; tree = BVHTree.FromPolygons(co.tolist(), t.tolist(), all_triangles=True)
    return sum(1 for i, j in tree.overlap(tree) if i < j and not (set(t[i]) & set(t[j])))
cape = bpy.data.objects[rep['native_cloths'][0]['object']]; thick = [m for m in cape.modifiers if m.type == 'SOLIDIFY']
BODY = ['Male_Peasant_Body', 'IB_Varangian_Lamellar_Torso', 'Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R',
        'Male_Peasant_Legs', 'Male_Peasant_Feet', 'IB_Spathion', 'IB_Scabbard', 'IB_Scabbard_Belt_Hanger', 'IB_Icon_Standard', 'IB_Helmet10_shell']
BANNERS = [r['object'] for r in rep['native_cloths'][1:]]
a0, a1 = rep['frames']['review_cycle']; rows = []
for f in range(a0, a1 + 1, 2):
    sc.frame_set(f); bpy.context.view_layer.update()
    rendered = tris(cape)
    for m in thick: m.show_viewport = False
    bpy.context.view_layer.update(); raw = tris(cape)
    for m in thick: m.show_viewport = True
    bpy.context.view_layer.update()
    row = {'frame': f, 'cape_body': {n: pairs(rendered, tris(bpy.data.objects[n])) for n in BODY},
           'cape_self_raw': self_pairs(raw), 'cape_hem_lowest_m': round(float(raw[0][:, 2].min()), 3),
           'banner_helmet': {b: pairs(tris(bpy.data.objects[b]), tris(bpy.data.objects['IB_Helmet10_shell'])) + pairs(tris(bpy.data.objects[b]), tris(bpy.data.objects['IB_Helmet10_plume'])) for b in BANNERS}}
    rows.append(row); print('## R86 audit', f, {k: v for k, v in row['cape_body'].items() if v}, 'self', row['cape_self_raw'], flush=True)
summary = {'frames': [r['frame'] for r in rows],
           'cape_body_max': {n: max(r['cape_body'][n] for r in rows) for n in BODY},
           'cape_self_raw_max': max(r['cape_self_raw'] for r in rows), 'banner_helmet_max': max(max(r['banner_helmet'].values()) for r in rows)}
(OUT / 'audit.json').write_text(json.dumps({'candidate_sha256': rep['candidate_sha256'], 'summary': summary, 'rows': rows,
    'limits': 'BVH triangle-pair counts at sampled frames; not penetration depth or continuous collision. Rendered cape includes the 2 mm thickness.'}, indent=1))
print('## R86 audit summary', json.dumps(summary), flush=True)
