"""Add a small symmetric shoulder-girdle reach; no limb stretch or finger edits."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;data=json.loads((ROOT/'targets.json').read_text());assert sha(bpy.data.filepath)==data['body_sha256']
action=rig.animation_data.action.copy();action.name='Lord_R15_Shoulder_Girdle_Body';action.use_fake_user=True;ac.play(rig,action)
scene.frame_set(0);bpy.context.view_layer.update();basis={s:rig.pose.bones['clavicle_'+s].matrix_basis.copy() for s in 'lr'}
visibility={o.name:o.hide_viewport for o in bpy.data.objects if o.type=='MESH'}
for name in visibility:bpy.data.objects[name].hide_viewport=True
for row in data['frames']:
 f=row['frame'];scene.frame_set(f);bpy.context.view_layer.update()
 t=max(0,min(1,(f-8)/20));t=t*t*(3-2*t)
 b={k:Vector(v) for k,v in row['arms']['l']['body_frame'].items()}
 for s,sign in [('l',-1),('r',1)]:
  pb=rig.pose.bones['clavicle_'+s];pb.matrix_basis=basis[s];bpy.context.view_layer.update();M=pb.matrix.copy()
  q=Quaternion(b['up'],math.radians(12*t*sign))@Quaternion(b['forward'],math.radians(-8*t*sign))
  pb.rotation_mode='QUATERNION'
  if f>8:pb.matrix=Matrix.Translation(M.translation)@q.to_matrix().to_4x4()@Matrix.Translation(-M.translation)@M
  else:pb.matrix_basis=basis[s]
  bpy.context.view_layer.update()
  assert math.degrees(M.to_quaternion().rotation_difference(pb.matrix.to_quaternion()).angle)<15.0,('Accumulated shoulder rotation',f,s)
  for prop in ['location','rotation_quaternion','scale']:pb.keyframe_insert(prop,frame=f)
 for s,c in row['arms'].items():
  c['fixed_parent_pose']={n:[list(r) for r in rig.pose.bones[n].matrix] for n in c['fixed_parent_pose']}
  S=rig.pose.bones['upperarm_'+s].head.copy();body={k:Vector(v) for k,v in c['body_frame'].items()}
  start=Vector(data['frames'][0]['arms'][s]['elbow_guide_rig'])
  goal=S+body['forward']*.20+body['up']*.17+body['out']*.03
  c['elbow_guide_rig']=list(start.lerp(goal,t))
for fc in ac.channelbag(action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
for name,hidden in visibility.items():bpy.data.objects[name].hide_viewport=hidden
scene.frame_set(0);target=ROOT/'Lord_R15_Shoulder_Body.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
data['body_sha256']=sha(target);data['allowed_body_joints']+=['clavicle_l','clavicle_r'];data['shoulder_girdle']='12 degree symmetric protraction and 8 degree elevation over f8..28; artistic range, not clinical limits'
(ROOT/'targets_shoulder.json').write_text(json.dumps(data,indent=2));print('## Shoulder body',data['body_sha256'],flush=True)
