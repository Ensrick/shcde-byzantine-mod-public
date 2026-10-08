"""Retain V2; prepare a closed anatomical-collider diagnostic."""
from intake import *
p=H/'simulate_v2.py';t=p.read_text(encoding='utf-8')
t=t.replace('shield_keys=[]; anchor_keys=[]','shield_keys=[]; anchor_keys=[]; bone_keys=[]')
t=t.replace("anchor_keys.append((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@local)","anchor_keys.append((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@local)\n bone_keys.append({p.name:(rig.matrix_world@p.matrix).copy() for p in rig.pose.bones})")
old="for n in colliders:\n o=bpy.data.objects[n]; b=rb(o,'PASSIVE','MESH'); b.kinematic=True; b.mesh_source='FINAL'; b.use_deform=True"
new="""for n in colliders[:3]:
 o=bpy.data.objects[n]; b=rb(o,'PASSIVE','MESH'); b.kinematic=True; b.mesh_source='FINAL'; b.use_deform=True
closed=[]
for n in colliders[3:5]:
 o=bpy.data.objects[n]; vertices,_=gk.world_mesh(o)
 assert len(vertices)==len(o.data.vertices)
 groups={}
 for v in o.data.vertices:
  valid=[(o.vertex_groups[g.group].name,g.weight) for g in v.groups if o.vertex_groups[g.group].name in bone_keys[0]]
  if not valid: continue
  name,weight=max(valid,key=lambda q:q[1])
  groups.setdefault(name,[]).append(v.index)
 for name,indices in groups.items():
  if len(indices)<4: continue
  bm=bone_keys[0][name]; inv=bm.inverted()
  local_points=[list(inv@Vector(vertices[i])) for i in indices]
  obj=mesh_object('R71_V3_Closed_'+name+'_'+n,local_points,[])
  obj.matrix_world=bm; obj.rotation_mode='QUATERNION'
  rb(obj,'PASSIVE','CONVEX_HULL').kinematic=True
  for f in range(1,401):
   obj.matrix_world=bone_keys[min(f,193)-1][name]
   obj.keyframe_insert('location',frame=f); obj.keyframe_insert('rotation_quaternion',frame=f); obj.keyframe_insert('scale',frame=f)
  for fc in obj.animation_data.action.fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
  closed.append({'object':obj.name,'bone':name,'vertices':len(indices)})
print('## closed anatomical hulls',json.dumps(closed),flush=True)"""
assert old in t;t=t.replace(old,new)
t=t.replace("stem='round_v2_free' if '--free' in sys.argv else 'round_v2_point'","stem='round_v3_free' if '--free' in sys.argv else 'round_v3_point'")
t=t.replace("'raw_frames':400,'fps':40}","'raw_frames':400,'fps':40,'closed_anatomical_colliders':closed,'warning':'bone hull approximation; actual surfaces must independently pass contact checks'}")
(H/'simulate_v3.py').write_text(t,encoding='utf-8')
print('Prepared V3 closed anatomical trial; V2 retained.')
