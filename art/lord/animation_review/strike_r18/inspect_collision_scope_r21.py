import bpy,sys,json,numpy as np
from pathlib import Path
P=Path(__file__).parent;sys.path.insert(0,str(P.parents[2]/'tools'));import gear_kit as gk
scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update();out={}
for name in ['Lord_R14_Lamellar_Torso','Lord_Guard_R3_Bound_Sleeve_R','Lord_Guard_R3_Bound_Sleeve_L','Male_Peasant_Arms']:
 q,t=gk.world_mesh(bpy.data.objects[name]);ids=np.unique(t);out[name]=dict(vertices=len(q),used=len(ids),all_bbox=[q.min(0).tolist(),q.max(0).tolist()],used_bbox=[q[ids].min(0).tolist(),q[ids].max(0).tolist()])
Path('D:/CodexArtBackups/lord-attack-r21/visible_collision_scope.json').write_text(json.dumps(out,indent=2));print('## collider scope',json.dumps(out),flush=True)
