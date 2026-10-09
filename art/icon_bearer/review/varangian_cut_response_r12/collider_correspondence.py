"""Compare the inherited and fresh actual-body colliders at the failed poses."""
import bpy,json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;p=Path(bpy.data.filepath)
rep=json.loads((p.parent/'receipt.json').read_text());assert hashlib.sha256(p.read_bytes()).hexdigest()==rep['candidate_sha256']
names=['Male_Peasant_Body','IB_R83F_ActualCollider_Male_Peasant_Body','IB_Cut_Response_R13_Actual_Male_Peasant_Body']
for name in names:
    o=bpy.data.objects[name];o.hide_viewport=False;o.hide_set(False)
    for m in o.modifiers:
        if m.type=='COLLISION':m.show_viewport=False
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
def geometry(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    co=np.array([ev.matrix_world @ v.co for v in me.vertices]);faces=[tuple(f.vertices) for f in me.polygons]
    ev.to_mesh_clear();return co,faces
records=[]
for f in (205,247,248,249,250,271,667):
    bpy.context.scene.frame_set(f);bpy.context.view_layer.update();reference,faces=geometry(bpy.data.objects[names[0]])
    for name in names[1:]:
        co,actual_faces=geometry(bpy.data.objects[name]);assert co.shape==reference.shape and actual_faces==faces
        records.append({'frame':f,'object':name,'actual_surface_max_error_mm':float(np.linalg.norm(co-reference,axis=1).max()*1000)})
properties=('thickness_outer','thickness_inner','cloth_friction','use_culling','use_normal')
result={'scene_sha256':rep['candidate_sha256'],'rows':records,'collider_settings':{n:{k:getattr(bpy.data.objects[n].collision,k) for k in properties} for n in names[1:]},'limits':'Seven enabled current-pose surface comparisons; diagnoses geometry/normal policy, not a continuous collision guarantee.'}
(HERE/'collider_correspondence.json').write_text(json.dumps(result,indent=2)+'\n');print('## actual collider correspondence',json.dumps(result),flush=True)
