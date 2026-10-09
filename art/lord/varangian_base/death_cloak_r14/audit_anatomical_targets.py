"""Actual saved neck/chest goals, not only the planning preflight."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH')
preflight=folder.parent/'unified_guard_v1/anatomical_collar_preflight_v2.json';d=json.loads(preflight.read_text());neck=set(d['safe_indices']['neck_01']);assert len(neck)==77
sockets=json.loads((folder.parent/'front_socket_preflight_v2.json').read_text());chest=set(range(1491,1524))|set(sockets['front_pins']);expected=neck|chest;assert len(expected)==116
g=cloth.vertex_groups[cl.settings.vertex_group_mass];weights={v.index:x.weight for v in cloth.data.vertices for x in v.groups if x.group==g.index and x.weight>0}
assert set(weights)==expected and all(abs(x-1)<1e-7 for x in weights.values())
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
body=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o!=cloth and o.name!='Lord_R11_Continuous_Cloak']
assert all('Cloth' not in o.name and 'Cloak' not in o.name and 'cloak' not in o.name for o in body)
body.append(bpy.data.objects['R14 thin helmet guard'])
bpy.context.scene.frame_set(120);bpy.context.view_layer.update()
rest=cloth.data.shape_keys.key_blocks['Fixed connected fabric rest'];matrices={n:(rig.matrix_world@rig.pose.bones[n].matrix).inverted() for n in ['neck_01','spine_03']}
local={i:matrices['neck_01' if i in neck else 'spine_03']@rest.data[i].co for i in expected}
minimum=1e9;minimum_z=1e9;error=0;bad=[]
for k in range(649):
 f=120+k/2;whole=int(f);bpy.context.scene.frame_set(whole,subframe=f-whole);bpy.context.view_layer.update();q,_=gk.world_mesh(cloth)
 trees=[(o.name,gk.world_bvh(o)) for o in body if len(o.data.vertices)]
 for i in sorted(expected):
  point=Vector(q[i]);minimum_z=min(minimum_z,float(point.z))
  if k%2==0:error=max(error,float(np.linalg.norm(q[i]-np.array((rig.matrix_world@rig.pose.bones['neck_01' if i in neck else 'spine_03'].matrix)@local[i]))))
  if point.z<.005:bad.append(dict(frame=f,index=i,z=float(point.z)))
  for name,tree in trees:
   hit=tree.find_nearest(point)
   if hit[0] is not None:
    minimum=min(minimum,float(hit[3]))
    if hit[3]<.005:bad.append(dict(frame=f,index=i,object=name,distance=float(hit[3])))
 if k%100==0:print('## Actual anatomical targets',f,'bad',len(bad),flush=True)
passed=not bad and error<1e-5
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),preflight_sha256=hashlib.sha256(preflight.read_bytes()).hexdigest(),samples=649,pins=116,neck_indices=sorted(neck),chest_indices=sorted(chest),weights_all_one=True,
 minimum_actual_distance_m=minimum,minimum_actual_z_m=minimum_z,maximum_integer_target_error_m=error,unsafe=bad,pass_targets=passed,
 scope='Actual116 saved mass pins and animated target geometry at649 times, including linear half-key interpolation, versus unchanged body/gear/helmet guard/z0 floor with5mm margins. Integer goals reproduce original neck/chest rigid bindings. Not simulated cloth acceptance.')
(folder/'anatomical_target_audit.json').write_text(json.dumps(result,indent=2));assert passed,bad[:3];print('## Actual anatomical target result',passed,minimum,error,flush=True)
