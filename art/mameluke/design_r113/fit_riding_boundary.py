"""Diagnose/fix the carried shaft against the unchanged sampled rear armor.

This is a narrow cached-geometry fit, followed by the full equipped native gate.
It never edits armor, source motion, hands or previous trial files.
"""
from pathlib import Path
import bpy,json,numpy as np,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'TASK.json').read_text())['output'])
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
row=next(a for a in json.loads((H/'scale_fitted_native_receipt.json').read_text()) if a['mode']=='riding');assert sha(row['scene'])==row['sha256'];bpy.ops.wm.open_mainfile(filepath=row['scene']);pole=bpy.data.objects['Mameluke_R113_BR_Supported_Lance'];canon=np.array([v.co[:] for v in pole.data.vertices]);tri=np.array([p.vertices[:] for p in pole.data.polygons]);armor=bpy.data.objects['R112_riding_Gear_19'];armor.data.calc_loop_triangles();at=np.array([p.vertices[:] for p in armor.data.loop_triangles])
assert sha(row['current_source']['cache'])==row['current_source']['cache_sha256'];assert sha(row['selected_border_rider']['cache'])==row['selected_border_rider']['sha256']
with np.load(row['current_source']['cache']) as a:indices=a['indices'];rear=a['gear_19']
with np.load(row['selected_border_rider']['cache']) as b:guides=b['guide']
actual=np.array([v.co[:] for v in armor.data.vertices]);assert np.max(np.abs(actual-rear[0]))<1e-7
trees=[BVHTree.FromPolygons(p,at,all_triangles=True) for p in rear];unshifted=[]
for g in guides:
    axis=Vector(g[1]-g[0]).normalized();rot=np.array(Vector((0,0,1)).rotation_difference(axis).to_matrix());unshifted.append(canon@rot.T+g[0])
unshifted=np.array(unshifted);baseline=np.array(row['fitted_offset_world_m']);m=np.array(pole.matrix_world);actual=canon@m[:3,:3].T+m[:3,3];assert np.max(np.abs(actual-unshifted[0]-baseline))<2e-6
trials=[]
for dx in [-.05,-.0625,-.075,-.0875]:
    for dy in [.15,.1625,.175,.1875]:
        off=np.array([dx,dy,0.]);hits=[]
        for phase,q,guard in zip(indices,unshifted,trees):
            cross=BVHTree.FromPolygons(q+off,tri,all_triangles=True).overlap(guard)
            if cross:hits.append({'phase':int(phase),'triangle_pairs':len(cross)})
        trials.append({'offset_world_m':off.tolist(),'hits':hits,'delta_from_standing_m':float(np.linalg.norm(off-baseline)),'norm_squared_m2':float(off@off)})
assert trials[0]['hits'],'Reproduce failed moving baseline before selecting a correction'
clear=sorted([a for a in trials if not a['hits']],key=lambda a:(a['delta_from_standing_m'],a['norm_squared_m2']));assert clear,'No bounded correction found'
record={'source_failed_native':row['scene'],'source_failed_native_sha256':row['sha256'],'actual_armor':'R50_Physics_Cataphract_R7_Hind_Quarter_Armor','cache_mesh_native_readback_verified':True,'samples':len(indices),'baseline_red':trials[0],'all_trials':trials,'selected':clear[0],'scope':'Actual unchanged rear-armor crossing correction only; full equipped gate still required on both outfits. No body/armor/guard/timing edits.','installed':False};(H/'riding_fit.json').write_text(json.dumps(record,indent=2)+'\n');print('## selected moving offset',json.dumps(record['selected']),flush=True)
