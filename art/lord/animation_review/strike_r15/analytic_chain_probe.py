"""Closed-form two-link reach and elbow-pole audition, isolated endpoint only.

Unlike the failed 14-angle least-squares searches, arm segment lengths and wrist
targets define the elbow circle. Only the elbow's swivel and bounded forearm /
wrist orientation are fitted. Original meshes/fists stay untouched. Broad
shoulder Euler bounds here are diagnostic, not a new production anatomy profile.
"""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;sys.path.insert(0,str(ROOT.parent/'fists_r8/aligned'));sys.path.insert(0,str(ROOT))
import left_controls as lc,right_controls as rc,controls
from mathutils.bvhtree import BVHTree
data=json.loads((ROOT/'targets_shoulder.json').read_text());assert sha(bpy.data.filepath)==data['body_sha256']
original=rig.animation_data.action;original.use_fake_user=True;draft=original.copy();draft.name='Lord_R15_Analytic_Chain_Endpoint_ONLY';ac.play(rig,draft)
scene.frame_set(0);bpy.context.view_layer.update();sourceW=Matrix(data['frames'][0]['weapon_world_matrix']);sourceQ=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_quaternion()
sourceA=bindings.forward_height(rig.matrix_world@rig.pose.bones['spine_03'].head)
sourceHands={s:rig.pose.bones['hand_'+s].matrix.copy() for s in 'lr'}
sourcePalms={s:bindings.forward_height(rig.matrix_world@sourceHands[s]@Vector(data['frames'][0]['arms'][s]['palm_hand_local_m'])) for s in 'lr'}
entry={n:rig.pose.bones[n].matrix_basis.copy() for s in 'lr' for n in data['frames'][0]['arms'][s]['setup']['names'].values()}
vis={o.name:o.hide_viewport for o in bpy.data.objects if o.type=='MESH'}
for n in vis:bpy.data.objects[n].hide_viewport=n not in ['Male_Peasant_Arms','Lord_R14_Lamellar_Torso','Lord_Varangian_Bracer_L','Lord_Varangian_Bracer_R']
scene.frame_set(44);bpy.context.view_layer.update();target=data['frames'][-1]
bodyDelta=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_quaternion()@sourceQ.inverted()
q=bodyDelta@Quaternion(Vector(data['frames'][0]['arms']['l']['body_frame']['out']),math.pi)
pivot=bindings.forward_height(rig.matrix_world@rig.pose.bones['spine_03'].head)+bodyDelta@Vector((.02,-.26,.03))
goal=q.to_matrix().to_4x4()@sourceW;socket={s:sourceW.inverted()@v for s,v in sourcePalms.items()};goal.translation=pivot-goal.to_3x3()@socket['l']
torso=bpy.data.objects['Lord_R14_Lamellar_Torso'];tv,tt=gk.world_mesh(torso);tree=BVHTree.FromPolygons(tv.tolist(),tt.tolist(),all_triangles=True);torso.hide_viewport=True
skin=bpy.data.objects['Male_Peasant_Arms'];av,at=gk.world_mesh(skin);regions={}
for s in 'lr':
 groups={g.index for g in skin.vertex_groups if g.name in ['lowerarm_'+s,'hand_'+s,'LORD_R7_TwistSkin' if s=='l' else 'LORD_R8_R_TwistSkin']}
 ids=np.array([sum(w.weight for w in v.groups if w.group in groups)>.6 for v in skin.data.vertices]);regions[s]=at[np.all(ids[at],axis=1)];assert len(regions[s])>20
records={};bestposes={}
for s,module in [('l',lc),('r',rc)]:
 c=target['arms'][s];setup=c['setup'];names=setup['names'];controls.configure(module,rig,setup,apply=True,attack_wrist=True)
 shoulder=rig.pose.bones[names['Shoulder']]
 for axis in 'xyz':setattr(shoulder.constraints[module.ROT],'min_'+axis,-math.pi);setattr(shoulder.constraints[module.ROT],'max_'+axis,math.pi)
 S,E0,H0=[rig.pose.bones[n+'_'+s].head.copy() for n in ['upperarm','lowerarm','hand']];a=(E0-S).length;b=(H0-E0).length
 # Desired rigid source-hand orientation, transformed back through the stature
 # map. The map is piecewise; actual equipped surface checks still decide fit.
 visualQ=q@sourceHands[s].to_quaternion();palmtarget=goal@socket[s]
 basis=visualQ.to_matrix()
 cols=[bindings.height_direction(palmtarget,basis.col[i],True) for i in range(3)]
 handQ=Matrix(cols).transposed().to_quaternion();scale=sourceHands[s].to_scale()
 # The post-skin stature map is anisotropic below the neck. Polar extraction
 # of three inverse-scaled axes alone shifts the palm channel. Preserve that
 # actual calibrated axis explicitly, without editing the hand or its fingers.
 channel=Vector(c['palm_axes']['width_hand_local']).normalized()
 wanted_channel=bindings.height_direction(palmtarget,visualQ@channel,True)
 handQ=(handQ@channel).rotation_difference(wanted_channel)@handQ
 wrist=rig.matrix_world.inverted()@bindings.inverse_height(palmtarget)-handQ.to_matrix()@Vector(tuple(v*k for v,k in zip(c['palm_hand_local_m'],scale)))
 v=wrist-S;distance=v.length;axis=v.normalized()
 if not abs(a-b)<distance<a+b:
  records[s]={'unreachable_target':True,'wrist_distance_m':distance,'native_chain_length_m':a+b,'acceptable_count':0}
  print('## Analytic unreachable',s,distance,a+b,flush=True);continue
 along=(a*a-b*b+distance*distance)/(2*distance);radius=math.sqrt(max(0,a*a-along*along));center=S+axis*along
 up=Vector(c['body_frame']['up']);u=up-axis*axis.dot(up)
 if u.length<.1:u=Vector((1,0,0))-axis*axis.x
 u.normalize();vperp=axis.cross(u).normalized();candidates=[]
 for degrees in range(0,360,10):
  E=center+radius*(u*math.cos(math.radians(degrees))+vperp*math.sin(math.radians(degrees)))
  U=(E-S).normalized();L=(wrist-E).normalized();hinge=U.cross(L).normalized();flex=math.degrees(U.angle(L))
  if not 10<=flex<=140:continue
  desiredShoulder=Matrix.Translation(S)@module.frame(hinge,U).to_4x4()
  # Derive the local rotation explicitly, avoiding PoseBone.matrix's compatible
  # Euler/transform-limit assignment route. Keep location and scale locked.
  parent=shoulder.parent
  basis=shoulder.bone.convert_local_to_pose(desiredShoulder,shoulder.bone.matrix_local,parent_matrix=parent.matrix,parent_matrix_local=parent.bone.matrix_local,invert=True)
  shoulder.rotation_euler=basis.to_quaternion().to_euler('XYZ')
  rig.pose.bones[names['Elbow']].rotation_euler=(math.radians(flex-setup['neutral_flex_deg']),0,0);bpy.context.view_layer.update()
  positional=max((rig.pose.bones['lowerarm_'+s].head-E).length,(rig.pose.bones['hand_'+s].head-wrist).length)
  if positional>.001:
   diagnostic={'side':s,'swivel_deg':degrees,'expected_shoulder':list(S),'actual_shoulder':list(rig.pose.bones['upperarm_'+s].head),'expected_elbow':list(E),'actual_elbow':list(rig.pose.bones['lowerarm_'+s].head),'expected_wrist':list(wrist),'actual_wrist':list(rig.pose.bones['hand_'+s].head),'flex_target':flex,'measured':module.measure(rig,setup),'shoulder_euler_deg':[math.degrees(a) for a in shoulder.rotation_euler],'controller_matrices':{key:[list(row) for row in rig.pose.bones[name].matrix] for key,name in names.items()}}
   diagnostic['desired_shoulder_matrix']=[list(row) for row in desiredShoulder]
   diagnostic['guarded_shoulder_matrix_error']=max(abs(shoulder.matrix[i][j]-desiredShoulder[i][j]) for i in range(4) for j in range(4))
   # Read-only temporary diagnostic: does the broad Euler constraint itself
   # alter an equivalent orientation? Restore it immediately; save no rig.
   guard=shoulder.constraints[module.ROT];was_muted=guard.mute;guard.mute=True;bpy.context.view_layer.update()
   diagnostic['rotation_guard_muted_shoulder_matrix_error']=max(abs(shoulder.matrix[i][j]-desiredShoulder[i][j]) for i in range(4) for j in range(4))
   diagnostic['rotation_guard_muted_elbow_error_mm']=(rig.pose.bones['lowerarm_'+s].head-E).length*1000
   guard.mute=was_muted;bpy.context.view_layer.update()
   (ROOT/'analytic_calibration_failure.json').write_text(json.dumps(diagnostic,indent=2))
   raise AssertionError(('Analytic chain/calibration mismatch',s,positional))
  def residual(x):
   rig.pose.bones[names['Forearm']].rotation_euler=(0,x[0],0);rig.pose.bones[names['Wrist']].rotation_euler=(x[1],0,x[2]);bpy.context.view_layer.update()
   actual=rig.pose.bones['hand_'+s].matrix.to_quaternion();rotation=(handQ.inverted()@actual).normalized()
   if rotation.w<0:rotation.negate()
   measured=module.measure(rig,setup)
   return np.r_[np.array(rotation)[1:]*100,math.radians(max(0,measured['actual_glove_to_forearm_deg']-38))*200]
  x=np.zeros(3);low=np.radians([-90,-40,-15]);high=-low;lam=.02
  for iteration in range(25):
   r=residual(x);J=np.column_stack([(residual(x+np.eye(3)[i]*.001)-r)/.001 for i in range(3)]);H=J.T@J
   step=np.linalg.solve(H+np.diag(np.maximum(np.diag(H),1))*lam,-J.T@r);xx=np.clip(x+step,low+1e-6,high-1e-6);rr=residual(xx)
   if rr@rr<r@r:x=xx;lam=max(1e-6,lam*.4)
   else:lam=min(1e8,lam*5)
  r=residual(x);measured=module.measure(rig,setup);palm=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(c['palm_hand_local_m']))
  av,_=gk.world_mesh(skin);contacts=len(BVHTree.FromPolygons(av.tolist(),regions[s].tolist(),all_triangles=True).overlap(tree))
  bracercontacts=len(gk.world_bvh(bpy.data.objects['Lord_Varangian_Bracer_'+s.upper()]).overlap(tree))
  actualWidth=bindings.height_direction(palm,rig.matrix_world.to_3x3()@rig.pose.bones['hand_'+s].matrix.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
  shaft=goal.col[2].to_3d().normalized();angle=math.degrees(actualWidth.angle(shaft));angle=min(angle,180-angle)
  error=(palm-palmtarget).length;acceptable=(not contacts and not bracercontacts and error<.004 and angle<12 and measured['actual_glove_to_forearm_deg']<40 and measured['upperarm_from_down_deg']<156)
  record={'swivel_deg':degrees,'controller_forearm_deg':math.degrees(x[0]),'controller_wrist_deg':[math.degrees(x[1]),0,math.degrees(x[2])],'orientation_cost':float(r@r),'forearm_torso_pairs':contacts,'bracer_torso_pairs':bracercontacts,'palm_error_mm':error*1000,'shaft_channel_deg':angle,'profiles':measured,'acceptable_measured_subset':acceptable}
  candidates.append(record)
  if acceptable:bestposes.setdefault(s,[]).append((float(r@r),{n:rig.pose.bones[n].matrix_basis.copy() for n in names.values()},record))
 records[s]={'wrist_target_rig':list(wrist),'circle_radius_m':radius,'candidates':candidates,'acceptable_count':len(bestposes.get(s,[]))}
 print('## Analytic chain',s,'acceptable',records[s]['acceptable_count'],flush=True)
 if s in bestposes:
  # Near-zero orientation residuals are not an ergonomic ranking. Prefer the
  # lowest measured wrist bend among already valid grip/contact candidates.
  best=min(bestposes[s],key=lambda x:(x[2]['profiles']['actual_glove_to_forearm_deg'],x[2]['palm_error_mm'],x[0]))
  for n,M in best[1].items():rig.pose.bones[n].matrix_basis=M
  records[s]['chosen']=best[2]
 else:
  for n,M in entry.items():
   if n in names.values():rig.pose.bones[n].matrix_basis=M
 bpy.context.view_layer.update()
(ROOT/'analytic_chain_report.json').write_text(json.dumps({'body_sha256':data['body_sha256'],'scope':'closed-form endpoint audition only; not a completed or approved action','arms':records},indent=2))
for n,hidden in vis.items():bpy.data.objects[n].hide_viewport=hidden
if all(s in bestposes for s in 'lr'):
 weapon=bpy.data.objects['Lord_Drawn_Spathion'];weapon.matrix_world=goal
 for n in entry:
  for prop in ['location','rotation_euler','scale']:rig.pose.bones[n].keyframe_insert(prop,frame=44)
 protected=data['protected'];j=joints()
 fingers=[n for n in protected['joints'] if any(n.startswith(d+'_') for d in ['thumb','index','middle','ring','pinky'])]
 assert len(fingers)==40 and all(j[n]==protected['joints'][n] for n in fingers), 'Original source fingers changed'
 assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items()), 'Original mesh/UV/weights changed'
 assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items()), 'Source material detail changed'
 assert all(acts()[n]==h for n,h in protected['actions'].items()), 'Protected source action changed'
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Lord_R15_Analytic_Chain_Endpoint_ONLY.blend'),compress=True)
 print('## Analytic endpoint saved; review and full action remain pending',flush=True)
