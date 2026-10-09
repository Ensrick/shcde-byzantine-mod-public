"""Read-only action-specific mantle/chest-space diagnosis."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent.parents[2]/'tools'))
import gear_kit as gk
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ob=bpy.data.objects['R2 physical cloak | Shoulder wrap']
rows=[];initial=None
for f in [0,10,20,40,81,120,162]:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(ob)
 pb=rig.pose.bones['spine_03'];T=rig.matrix_world@pb.matrix@pb.bone.matrix_local.inverted()@rig.matrix_world.inverted()
 local=np.array([T.inverted()@Vector(p) for p in v])
 if initial is None:initial=local
 rows.append(dict(frame=f,bounds=[v.min(0).tolist(),v.max(0).tolist()],chest_relative_maximum_change_m=float(np.linalg.norm(local-initial,axis=1).max()),hem_ends=v[[693,1225]].tolist()))
r=dict(shape_action=ob.data.shape_keys.animation_data.action.name if ob.data.shape_keys and ob.data.shape_keys.animation_data and ob.data.shape_keys.animation_data.action else None,observations=rows)
Path(sys.argv[-1]).write_text(json.dumps(r,indent=2));print('## Mantle motion',json.dumps(r),flush=True)
