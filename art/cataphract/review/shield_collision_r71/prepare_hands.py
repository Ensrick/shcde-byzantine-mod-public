from intake import *
t=(H/'simulate_candidate.py').read_text(encoding='utf-8')
old="print('## closed anatomical hulls',json.dumps(closed),flush=True)"
new="""# The masked glove's evaluated vertex count differs from its base mesh.
# Fit closed hand envelopes from actual visible vertices, not empty group IDs.
glove_points,_=gk.world_mesh(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'])
names=['hand_l','hand_r'];heads=np.array([bone_keys[0][n].translation for n in names])
assignment=np.argmin(np.linalg.norm(glove_points[:,None,:]-heads[None,:,:],axis=2),axis=1)
for index,name in enumerate(names):
 bm=bone_keys[0][name];inv=bm.inverted()
 local_points=np.array([list(inv@Vector(p)) for p in glove_points[assignment==index]])
 assert len(local_points)>20,(name,'empty glove collider')
 middle=local_points.mean(0);vectors=local_points-middle;lengths=np.linalg.norm(vectors,axis=1)
 local_points=(local_points+vectors/np.maximum(lengths[:,None],1e-8)*.015).tolist()
 obj=mesh_object('R71_Actual_Mitten_Collider_'+name,local_points,[]);obj.matrix_world=bm;obj.rotation_mode='QUATERNION';rb(obj,'PASSIVE','CONVEX_HULL').kinematic=True
 for f in range(1,401):
  obj.matrix_world=bone_keys[min(f,193)-1][name]
  for prop in ['location','rotation_quaternion','scale']:obj.keyframe_insert(prop,frame=f)
 for fc in obj.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 closed.append({'object':obj.name,'bone':name,'vertices':len(local_points),'source':'actual evaluated masked mitten glove'})
print('## closed anatomical hulls',json.dumps(closed),flush=True)"""
assert old in t;t=t.replace(old,new)
(H/'simulate_with_hands.py').write_text(t,encoding='utf-8')
