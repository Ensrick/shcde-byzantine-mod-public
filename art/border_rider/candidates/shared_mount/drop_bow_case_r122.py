"""R122 one-shot bow case drop: native Bullet after horse fall begins.
No rider/horse/cape pose edits. New rigid case proxy collides with copied
animated horse/legs/armor, then its sampled rigid transforms replace only
the new bow mount. Original physics rig/colliders not modified.
"""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
import numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import bow_case_r122 as a
OUT=a.OUT;sha=a.sha

def add_rb(o,kind,shape):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
 bpy.ops.rigidbody.object_add();rb=o.rigid_body;rb.type=kind;rb.collision_shape=shape;rb.use_margin=True;rb.collision_margin=.002;rb.friction=.85;rb.restitution=0
 return rb

def main():
 name=sys.argv[sys.argv.index('--')+1];rec=json.loads((OUT/(name+'_receipt.json')).read_text());source=a.R/rec['candidate'];assert sha(source)==rec['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(source));sc=bpy.context.scene;start,end=rec['start'],rec['end'];before,protected=a.protected_samples(start,end)
 assert not sc.rigidbody_world,'Existing physics world requires separate island instead of overwriting it'
 root=bpy.data.objects['BR_R122_Horse_Saddle_Bow_Mount'];parts=[bpy.data.objects[n] for n in rec['added_objects']]
 original_matrices=[]
 for f in range(start,end+1):sc.frame_set(f);original_matrices.append(root.matrix_world.copy())
 sc.frame_set(start);points=np.concatenate([a.world_co(o) for o in parts]);center=Vector(points.mean(0));origin=root.matrix_world.inverted()@center
 verts=[tuple(Vector(v)-center) for v in points]
 # Bullet calculates the convex hull from the combined original gear points.
 me=bpy.data.meshes.new('BR_R122_Drop_Proxy');me.from_pydata(verts,[],[])
 proxy=bpy.data.objects.new('BR_R122_Drop_Proxy',me);sc.collection.objects.link(proxy);proxy.hide_render=True;proxy.rotation_mode='QUATERNION'
 rb=add_rb(proxy,'ACTIVE','CONVEX_HULL');rb.mass=.75;rb.linear_damping=.85;rb.angular_damping=.90
 release=start+10
 for f,m in zip(range(start,end+1),original_matrices):
  proxy.matrix_world=m@Matrix.Translation(origin)
  for channel in ('location','rotation_quaternion','scale'):proxy.keyframe_insert(data_path=channel,frame=f)
  rb.kinematic=f<release;proxy.keyframe_insert(data_path='rigid_body.kinematic',frame=f)
 for fc in proxy.animation_data.action.fcurves:
  for p in fc.keyframe_points:p.interpolation='CONSTANT' if fc.data_path=='rigid_body.kinematic' else 'LINEAR'
 collision_names=[]
 targets=[o for o in sc.objects if not o.hide_render and o.type=='MESH' and (o.name.startswith('BR_R89_Display_Warrior_Part_') or o.name=='BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF' or o.name=='BR_R89_Display_BR_Quiver')]
 for o in targets:
  copy=o.copy();copy.data=o.data.copy();copy.name='BR_R122_Collider_'+o.name;sc.collection.objects.link(copy);copy.animation_data_clear();copy.hide_render=True
  for m in list(copy.modifiers):
   if m.type in ('CLOTH','COLLISION'):copy.modifiers.remove(m)
  body=add_rb(copy,'PASSIVE','MESH');body.kinematic=True;body.use_deform=True;body.mesh_source='FINAL';collision_names.append(copy.name)
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0));ground=bpy.context.object;ground.name='BR_R122_Drop_Ground';ground.hide_render=True;add_rb(ground,'PASSIVE','BOX');collision_names.append(ground.name)
 world=sc.rigidbody_world;world.substeps_per_frame=12;world.solver_iterations=30;world.point_cache.frame_start=start;world.point_cache.frame_end=end
 sc.frame_start=start;sc.frame_end=end;poses=[]
 for f in range(start,end+1):
  sc.frame_set(f);ev=proxy.evaluated_get(bpy.context.evaluated_depsgraph_get());poses.append(ev.matrix_world.copy()@Matrix.Translation(-origin))
  if (f-start)%30==0:print('## R122 native bow case fall',name,f,flush=True)
 # Remove only owned collision simulation. Bake display-only transforms.
 sc.rigidbody_world.enabled=False
 for o in [proxy,ground]+[bpy.data.objects[n] for n in collision_names if n!=ground.name]:
  if o.rigid_body:
   bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_remove()
  o.hide_render=True
 root.animation_data_clear();previous=None
 for f,m in zip(range(start,end+1),poses):
  root.matrix_world=m
  if previous is not None and root.rotation_quaternion.dot(previous)<0:root.rotation_quaternion.negate()
  previous=root.rotation_quaternion.copy()
  for channel in ('location','rotation_quaternion','scale'):root.keyframe_insert(data_path=channel,frame=f)
 for fc in root.animation_data.action.fcurves:
  for p in fc.keyframe_points:p.interpolation='LINEAR'
 # Hold settled final pose without any after-death bobbing.
 sc.frame_set(end);dest=OUT/'_work'/(name+'_horse_cased_grounded_r122.blend');assert not dest.exists()
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(dest));after,after_names=a.protected_samples(start,end);assert before==after and protected==after_names
 z=[]
 for f in range(start,end+1):
  bpy.context.scene.frame_set(f);z.append(min(float(a.world_co(bpy.data.objects[n])[:,2].min()) for n in rec['added_objects'] if 'Suspension' not in n))
 out={**rec,'horse_mounted_candidate':rec['candidate'],'horse_mounted_candidate_sha256':rec['candidate_sha256'],'candidate':dest.relative_to(a.R).as_posix(),'candidate_sha256':sha(dest),
   'death_drop':dict(method='Native Bullet rigid case proxy; copied animated horse/body colliders, passive floor; transforms baked, original body/horse/cape exact',release_frame=release,horse_mounted_until_frame=release-1,collision_proxies=len(collision_names),minimum_equipment_z_m=min(z),last_equipment_z_m=z[-1],protected_visible_meshes=len(protected),protected_frames=len(before)),
   'mount':'Horse Torso2 until fall release; passive cased bow falls/settles as one rigid assembly, never rider-bone mounted',
   'state':'PROPOSED'}
 (OUT/(name+'_receipt.json')).write_text(json.dumps(out,indent=2))
 print('## R122 native grounded case saved',name,min(z),z[-1],flush=True)
if __name__=='__main__':main()
