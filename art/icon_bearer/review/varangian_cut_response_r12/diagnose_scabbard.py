"""Actual native scabbard contacts, collider correspondence, and exclusion weights."""
import bpy,json,hashlib,math
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;p=Path(bpy.data.filepath);rep=json.loads((p.parent/'receipt.json').read_text())
assert hashlib.sha256(p.read_bytes()).hexdigest()==rep['candidate_sha256']
solver=bpy.data.objects[rep['native_cloths'][0]['solver']];cm=next(m for m in solver.modifiers if m.type=='CLOTH')
cape=bpy.data.objects[rep['native_cloths'][0]['object']];scabbard=bpy.data.objects['IB_Scabbard']
colliders=[o for o in cm.collision_settings.collection.objects if o.get('collision_source')=='IB_Scabbard' or o.name.endswith('_Collider_IB_Scabbard')]
assert len(colliders)==1,[o.name for o in colliders]
col=colliders[0]
for o in (cape,scabbard,col):o.hide_viewport=False;o.hide_set(False)
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type in ('CLOTH','COLLISION'):m.show_viewport=False
solid=next(m for m in cape.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False
def geom(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();co=[ev.matrix_world @ v.co for v in me.vertices];tri=[tuple(f.vertices) for f in me.loop_triangles];ev.to_mesh_clear();return BVHTree.FromPolygons(co,tri,all_triangles=True),np.array(co),tri
rows=[]
for i in range(25):
    f=500+i/4;bpy.context.scene.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    st,sco,_=geom(scabbard);_,cco,_=geom(col);ct,co,tri=geom(cape);pairs=ct.overlap(st);ids={i for c,_ in pairs for i in tri[c]}
    groups={i:{g.name:next((v.weight for v in solver.data.vertices[i].groups if v.group==g.index),0) for g in solver.vertex_groups} for i in ids}
    assert cco.shape==sco.shape
    rows.append({'frame':f,'native_crossings':len(pairs),'native_vertex_distances_mm':{i:st.find_nearest(tuple(co[i]))[3]*1000 for i in ids},'contact_vertex_groups':groups,'collider_max_geometry_difference_mm':float(np.linalg.norm(cco-sco,axis=1).max()*1000)})
out={'scene_sha256':rep['candidate_sha256'],'collider':col.name,'collision_settings':{n:getattr(col.collision,n) for n in ('thickness_outer','thickness_inner','cloth_friction','use_culling','use_normal')},'cloth_collision_distance':cm.collision_settings.distance_min,'rows':rows,'limits':'25 quarter-native contact/collider poses; no simulation, scene save or continuous proof.'}
(HERE/'scabbard_diagnosis.json').write_text(json.dumps(out,indent=2)+'\n');print('## scabbard diagnosis',out['collider'],out['collision_settings'],[(r['frame'],r['native_crossings'],r['collider_max_geometry_difference_mm']) for r in rows],flush=True)
