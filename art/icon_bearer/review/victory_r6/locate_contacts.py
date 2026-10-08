"""Locate every actual audited cape/body crossing in the saved R7 candidate."""
import bpy,json,sys,math
import numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
OUT=Path(bpy.data.filepath).parent
r=json.loads((OUT/'receipt.json').read_text(encoding='utf-8'));sc=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ac.play(rig,bpy.data.actions[r['action']])
cape=bpy.data.objects[r['native_cloths'][0]['object']];body=bpy.data.objects['Male_Peasant_Body']
def mesh(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    co=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices]);tris=[list(t.vertices) for t in me.loop_triangles]
    mats=[t.material_index for t in me.loop_triangles];ev.to_mesh_clear()
    return co,np.array(tris),mats
cg=cape.vertex_groups['R85 original sewn neckline only'];pins={v.index for v in cape.data.vertices if any(g.group==cg.index and g.weight>.99999 for g in v.groups)}
rows=[];raw_counts={}
audit=json.loads((OUT/'audit.json').read_text(encoding='utf-8'))
frames=[r['frame'] for r in audit['rows'] if r['cape_body']['Male_Peasant_Body']]
for f in frames:
    sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    C,T,cm=mesh(cape);B,U,bm=mesh(body)
    overlap=BVHTree.FromPolygons(C.tolist(),T.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(B.tolist(),U.tolist(),all_triangles=True))
    for i,j in overlap:
        ids=T[i];original=ids%len(cape.data.vertices)
        rows.append({'frame':f,'cape_triangle':i,'cape_vertices':ids.tolist(),'sewn_vertices':sum(int(v) in pins for v in original),
                     'cape_centroid':C[ids].mean(axis=0).tolist(),'body_material':body.data.materials[bm[j]].name,
                     'body_centroid':B[U[j]].mean(axis=0).tolist()})
    thick=[m for m in cape.modifiers if m.type=='SOLIDIFY']
    old=[m.show_viewport for m in thick]
    for m in thick:m.show_viewport=False
    bpy.context.view_layer.update();C,T,cm=mesh(cape)
    raw_counts[str(f)]=len(BVHTree.FromPolygons(C.tolist(),T.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(B.tolist(),U.tolist(),all_triangles=True)))
    for m,v in zip(thick,old):m.show_viewport=v
    bpy.context.view_layer.update()
report={'candidate_sha256':r['candidate_sha256'],'contacts':rows,'raw_unthickened_counts':raw_counts,'limits':'Triangle centroids and pin membership locate crossings; not measured penetration depth.'}
(OUT/'contact_locations.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## located contacts',len(rows),'minimum sewn corners',min((x['sewn_vertices'] for x in rows),default=None),'raw',raw_counts,flush=True)
