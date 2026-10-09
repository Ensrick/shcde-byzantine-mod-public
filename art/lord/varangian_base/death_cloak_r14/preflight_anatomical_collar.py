"""Read-only original inner-neckline trajectories under anatomical bindings."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update()
ids=list(range(49))+list(range(735,784))+list(range(1470,1491));assert len(ids)==119
v=np.array([tuple(cloth.data.shape_keys.key_blocks['Fixed connected fabric rest'].data[i].co) for i in ids])
names=['neck_01','Head','spine_03'];local={n:[(rig.matrix_world@rig.pose.bones[n].matrix).inverted()@Vector(p) for p in v] for n in names}
body=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name!='Lord_R11_Continuous_Cloak']
scores={n:{i:dict(distance=1e9,floor_z=1e9,nearest=None,frame=None) for i in ids} for n in names}
for k in range(649):
 f=120+k/2;whole=int(f);bpy.context.scene.frame_set(whole,subframe=f-whole);bpy.context.view_layer.update()
 trees=[(o.name,gk.world_bvh(o)) for o in body if len(o.data.vertices)]
 if 'R14 thin helmet guard' in bpy.data.objects:trees.append(('R14 thin helmet guard',gk.world_bvh(bpy.data.objects['R14 thin helmet guard'])))
 for n in names:
  T=rig.matrix_world@rig.pose.bones[n].matrix
  for i,p in zip(ids,local[n]):
   q=T@p;s=scores[n][i];s['floor_z']=min(s['floor_z'],float(q.z))
   for ob,tree in trees:
    hit=tree.find_nearest(q)
    if hit[0] is not None and hit[3]<s['distance']:s.update(distance=float(hit[3]),nearest=ob,frame=f)
 if k%100==0:print('## Anatomical collar preflight',f,flush=True)
safe={n:[i for i in ids if scores[n][i]['distance']>=.005 and scores[n][i]['floor_z']>=.005] for n in names}
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),samples=649,inner_neckline_indices=ids,bone_scores=scores,safe_indices=safe,
 source_positions={i:p.tolist() for i,p in zip(ids,v)},scope='Original119 inner-neckline and central bridge source vertices, rigid anatomical neck/head/chest alternatives at649 times against actual body/gear/helmet plus thin guard and z0 floor.5mm distance and floor margins unchanged. No skinning, model, animation or simulated cloth acceptance.')
(folder/'anatomical_collar_preflight.json').write_text(json.dumps(result,indent=2));print('## Collar safe counts',{n:len(x) for n,x in safe.items()},flush=True)
