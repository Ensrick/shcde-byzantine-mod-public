import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
m=json.loads((HERE.parent/'design_r5/manifest.json').read_text());p=Path(m['candidate'])
assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update()
out={}
for name in ('Mameluke_Seljuk_Eagle_Helmet','CC0_Head_Only','CC0_Eyes','CC0_Eyebrows'):
 o=bpy.data.objects[name];co,tris=gk.world_mesh(o)
 out[name]={'bounds':[co.min(0).tolist(),co.max(0).tolist()],'center':co.mean(0).tolist(),
            'vertices':len(co),'matrix_world':list(map(list,o.matrix_world))}
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
out['head_bone_world']=list(map(list,rig.matrix_world@rig.pose.bones['Head'].matrix))
bone=rig.matrix_world@rig.pose.bones['Head'].matrix
frame=Matrix((bone.to_3x3().col[0].normalized(),-bone.to_3x3().col[2].normalized(),bone.to_3x3().col[1].normalized())).transposed().to_4x4();frame.translation=bone.translation
out['anatomical_head_frame']=list(map(list,frame))
skin,_=gk.world_mesh(bpy.data.objects['CC0_Head_Only']);eyes,_=gk.world_mesh(bpy.data.objects['CC0_Eyes'])
inv=np.array(frame.inverted());local=skin@inv[:3,:3].T+inv[:3,3];eye_local=eyes@inv[:3,:3].T+inv[:3,3]
selected=local[local[:,2]>eye_local[:,2].mean()-.055]
out['scalp_region']={'bounds':[selected.min(0).tolist(),selected.max(0).tolist()],'vertices':len(selected),'eye_center':eye_local.mean(0).tolist()}
out['original_helmet_head_triangle_pairs']=len(gk.world_bvh(bpy.data.objects['CC0_Head_Only']).overlap(gk.world_bvh(bpy.data.objects['Mameluke_Seljuk_Eagle_Helmet'])))
(HERE/'measurements.json').write_text(json.dumps(out,indent=2));print('## helmet/head measurements',json.dumps(out),flush=True)
