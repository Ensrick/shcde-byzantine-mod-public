"""Diagnose exclusion weights, true native cloth, and collider correspondence."""
import bpy,json,hashlib,math
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;p=Path(bpy.data.filepath);rep=json.loads((p.parent/'receipt.json').read_text())
solver=bpy.data.objects[rep['native_cloths'][0]['solver']];cm=next(m for m in solver.modifiers if m.type=='CLOTH')
cape=bpy.data.objects[rep['native_cloths'][0]['object']];body=bpy.data.objects['Male_Peasant_Body']
old=bpy.data.objects['IB_R83F_ActualCollider_Male_Peasant_Body'];new=bpy.data.objects['IB_Cut_Response_R13_Actual_Male_Peasant_Body']
for o in (cape,body,old,new):o.hide_viewport=False;o.hide_set(False)
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type in ('CLOTH','COLLISION'):m.show_viewport=False
def geom(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    co=[ev.matrix_world @ v.co for v in me.vertices];tri=[tuple(f.vertices) for f in me.loop_triangles]
    ev.to_mesh_clear();return BVHTree.FromPolygons(co,tri,all_triangles=True),np.array(co),tri
solid=[m for m in cape.modifiers if m.type=='SOLIDIFY'];assert len(solid)==1
rows=[]
for f in (247,247.25,247.5,247.75,248,249,249.5,250):
    bpy.context.scene.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    bt,bc,_=geom(body);ct,co,tri=geom(cape);pairs=ct.overlap(bt);ids={i%len(solver.data.vertices) for c,_ in pairs for i in tri[c]}
    solid[0].show_viewport=False;nt,nco,ntri=geom(cape);raw_pairs=nt.overlap(bt);solid[0].show_viewport=True
    groups={i:{g.name:next((v.weight for v in solver.data.vertices[i].groups if v.group==g.index),0) for g in solver.vertex_groups} for i in ids}
    correspondence={}
    for collider in (old,new):
        _,colco,_=geom(collider);assert colco.shape==bc.shape
        correspondence[collider.name]=float(np.linalg.norm(colco-bc,axis=1).max()*1000)
    distances=[bt.find_nearest(tuple(nco[i]))[3]*1000 for i in ids]
    rows.append({'frame':f,'display_crossings':len(pairs),'native_surface_crossings':len(raw_pairs),'contact_vertex_groups':groups,'native_vertex_body_distance_mm':distances,'collider_max_geometry_difference_mm':correspondence})
props=('use_culling','use_normal','thickness_outer','thickness_inner')
r={'scene_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'cloth_collision_inputs':{k:getattr(cm.collision_settings,k) for k in ('distance_min','collision_quality','vertex_group_object_collisions','vertex_group_self_collisions')},'collider_inputs':{o.name:{k:getattr(o.collision,k) for k in props} for o in (old,new)},'rna_descriptions':{k:old.collision.bl_rna.properties[k].description for k in ('use_culling','use_normal')},'rows':rows,'limits':'Saved integer/fractional geometry and native-surface-versus-thickness diagnostics. Not continuous contact, vertex signed containment or author review.'}
(HERE/'collision_diagnosis_r13.json').write_text(json.dumps(r,indent=2)+'\n')
print('## collision diagnosis',json.dumps({k:v for k,v in r.items() if k!='rows'}),flush=True)
print('## phase contact',[(x['frame'],x['display_crossings'],x['native_surface_crossings'],x['collider_max_geometry_difference_mm']) for x in rows],flush=True)
