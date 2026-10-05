"""Separate pose-calibrated left-arm rig; preserve the Lord and source actions."""
from pathlib import Path
R7_FILE=Path(__file__).resolve()
p=R7_FILE.parent.parent/'tilted_guard_r5.py'
__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(R7_FILE);HERE=R7_FILE.parent
sys.path.insert(0,str(HERE));import controls
SOURCE=OUT/'Lord_Guard_R5_Tilted_Two_Handed.blend'
assert sha(bpy.data.filepath)=='5acec56f53a42be26d27bb5d7407212c9ddbc635aaf0c7a64b282acb5e219ee2'
OUT=HERE;original=rig.animation_data.action;original.use_fake_user=True;protected=snapshot()
surface=lambda o:digest({'co':[v.co[:] for v in o.data.vertices],
 'faces':[(v.vertices[:],v.material_index) for v in o.data.polygons],
 'uv':[[d.uv[:] for d in l.data] for l in o.data.uv_layers]})
geometry={n:surface(bpy.data.objects[n]) for n in protected['meshes']}
draft=original.copy();draft.name='Lord_R7_Left_Arm_Native_Control_Candidate';draft.use_fake_user=True;ac.play(rig,draft)
for fc in list(ac.channelbag(draft).fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{p}_l"]') for p in ['upperarm','lowerarm','hand']):ac.channelbag(draft).fcurves.remove(fc)
for n in ['upperarm_l','lowerarm_l','hand_l']:rig.pose.bones[n].matrix_basis=Matrix(BASE['protected']['joints'][n])
bpy.context.view_layer.update();cal=calibrate('l');hand0=rig.pose.bones['hand_l'].matrix.copy()
srcp=rig.matrix_world.inverted()@bindings.inverse_height(cal['palm'])
D=rig.matrix_world.inverted().to_3x3()@bindings.height_direction(cal['palm'],cal['D'],True)
W=rig.matrix_world.inverted().to_3x3()@bindings.height_direction(cal['palm'],cal['W'],True)
palm_local=hand0.inverted()@srcp
socket_axes={'long_hand_local':list(hand0.to_3x3().inverted()@D),'width_hand_local':list(hand0.to_3x3().inverted()@W)}
before={o.name:gk.world_mesh(o)[0] for o in bpy.data.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)}
before_bones={pb.name:pb.matrix.copy() for pb in rig.pose.bones}
setup=controls.install(rig,socket_axes['long_hand_local'])
bpy.context.view_layer.update()
print('## Before new weights skin errors',json.dumps({n:float(np.max(np.abs(co-gk.world_mesh(bpy.data.objects[n])[0]))) for n,co in before.items() if len(co)}),flush=True)
print('## Forearm deform properties',json.dumps({n:{'deform':rig.data.bones[n].use_deform,'bbone_segments':rig.data.bones[n].bbone_segments,'envelope':rig.data.bones[n].use_envelope_multiply,'channel':[list(row) for row in rig.pose.bones[n].matrix_channel]} for n in ['upperarm_l','lowerarm_l','hand_l',setup['names']['TwistSkin']]}),flush=True)
lo_now=rig.pose.bones['lowerarm_l'];skin_now=rig.pose.bones[setup['names']['TwistSkin']]
print('## neutral skin-frame diagnostic',json.dumps({'lower_pose':[list(r) for r in lo_now.matrix],
 'skin_pose':[list(r) for r in skin_now.matrix],'lower_rest':[list(r) for r in lo_now.bone.matrix_local],
 'skin_rest':[list(r) for r in skin_now.bone.matrix_local]}),flush=True)
assert max(abs(lo_now.matrix[i][j]-skin_now.matrix[i][j]) for i in range(4) for j in range(4))<3e-6,'Twist helper neutral pose must match forearm'
assert max(abs(lo_now.bone.matrix_local[i][j]-skin_now.bone.matrix_local[i][j]) for i in range(4) for j in range(4))<3e-6,'Twist helper neutral bind must match forearm'
# Split only existing left forearm weights. Use corrected pre-height bind
# coordinates where present. Zero helper rotation reproduces the source shape.
changed={}
lo=rig.data.bones['lowerarm_l'];a=lo.head_local;b=lo.tail_local;direction=(b-a).normalized()
for obj in bpy.data.objects:
 if obj.type!='MESH' or obj.name not in before:continue
 group=obj.vertex_groups.get('lowerarm_l')
 if group is None:continue
 selected=[(v.index,next((g.weight for g in v.groups if g.group==group.index),0)) for v in obj.data.vertices]
 selected=[(i,w) for i,w in selected if w>1e-7]
 if not selected:continue
 # Avoid accidentally changing a separate donor object's shared mesh weights.
 old_weight_snapshot=[[(g.group,g.weight) for g in v.groups] for v in obj.data.vertices]
 old_index=group.index
 obj.data=obj.data.copy()
 # Replacing Mesh data invalidates the cached VertexGroup RNA reference.
 # Reacquire it or .add() silently fails, leaving doubled weight totals.
 group=obj.vertex_groups['lowerarm_l'];assert group.index==old_index
 new=obj.vertex_groups.new(name=setup['names']['TwistSkin'])
 coords=obj.data.attributes.get('Lord_guard_preheight_bind_position');tr=rig.matrix_world.inverted()@obj.matrix_world;num=0
 for i,w in selected:
  position=coords.data[i].vector if coords else obj.data.vertices[i].co
  t=1.0 if obj.name=='Lord_Varangian_Bracer_L' else float(np.clip(((tr@position-a).dot(direction)/(b-a).length-.25)/.55,0,1))
  if obj.name!='Lord_Varangian_Bracer_L':t=t*t*(3-2*t)
  if t<=0:continue
  group.add([i],w*(1-t),'REPLACE');new.add([i],w*t,'REPLACE');num+=1
 changed[obj.name]={'selected_forearm_vertices':len(selected),'changed_vertices':num}
 for vertex,old in zip(obj.data.vertices,old_weight_snapshot):
  current={g.group:g.weight for g in vertex.groups};current[old_index]=current.get(old_index,0)+current.pop(new.index,0)
  ref=dict(old)
  assert max((abs(current.get(k,0)-ref.get(k,0)) for k in set(current)|set(ref)),default=0)<2e-6,(obj.name,vertex.index,'weight conservation')
 if obj.name=='Lord_Nordwar_Glove_L':
  print('## glove weight diagnostic',json.dumps({'indices':[old_index,group.index,new.index],
   'modifiers':[(m.name,m.type,getattr(m,'use_deform_preserve_volume',None),getattr(m,'use_bone_envelopes',None)) for m in obj.modifiers],
   'weights':[(i,old_weight_snapshot[i],[(g.group,g.weight) for g in obj.data.vertices[i].groups]) for i,w in selected[:6]]}),flush=True)
rig.data.update_tag();rig.update_tag(refresh={'DATA'});bpy.context.view_layer.update()
bpy.context.view_layer.update();identity={}
bone_errors={n:max(abs(M[i][j]-rig.pose.bones[n].matrix[i][j]) for i in range(4) for j in range(4)) for n,M in before_bones.items()}
print('## all neutral bone errors',json.dumps({n:e for n,e in bone_errors.items() if e>3e-6}),flush=True)
for n,co in before.items():
 after=gk.world_mesh(bpy.data.objects[n])[0];assert co.shape==after.shape,n
 error=float(np.max(np.abs(co-after))) if len(co) else None
 identity[n]={'vertices':len(co),'max_neutral_surface_error_m':error}
print('## all neutral skin errors',json.dumps({n:d for n,d in identity.items() if d['max_neutral_surface_error_m'] and d['max_neutral_surface_error_m']>5e-6}),flush=True)
assert max(d['max_neutral_surface_error_m'] or 0 for d in identity.values())<5e-6,'Neutral skin identity failed; see per-mesh diagnostics'
for n,h in geometry.items():assert surface(bpy.data.objects[n])==h,n
assert {n:material_hash(bpy.data.materials[n]) for n in protected['materials']}==protected['materials']
assert {n:acts()[n] for n in protected['actions']}==protected['actions']
assert all(joints()[n]==M for n,M in protected['joints'].items() if n not in ['upperarm_l','lowerarm_l','hand_l'])
controls.validate(rig,setup);controls.profile(rig,setup)
target=HERE/'Lord_R7_Arm_Control_Neutral.blend';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
names=set(setup['names'].values())|{'upperarm_l','lowerarm_l','hand_l'}
bones={n:{'rest':[list(r) for r in rig.data.bones[n].matrix_local],'parent':rig.data.bones[n].parent.name,
 'basis':[list(r) for r in rig.pose.bones[n].matrix_basis]} for n in names}
parents={d['parent'] for d in bones.values() if d['parent'] not in bones}
record={'setup':setup,'protected':protected,'raw_geometry_uv':geometry,'neutral_evaluated_identity':identity,
 'forearm_weight_changes':changed,'bones':bones,'fixed_parent_pose':{n:[list(row) for row in rig.pose.bones[n].matrix] for n in parents},
 'palm_hand_local_m':list(palm_local),'palm_axes':socket_axes,'rig_world':[list(row) for row in rig.matrix_world],
 'source_sha256':sha(SOURCE),'neutral_sha256':sha(target),'scripts_sha256':{str(q):sha(q) for q in [Path(__file__),Path(controls.__file__),p]},
 'desired_palm_world':json.loads((SOURCE.parent/'manifest.json').read_text())['palms']['l']['target_palm_world_m'],
 'shaft_axis_world':json.loads((SOURCE.parent/'manifest.json').read_text())['shaft_axis_world'],
 'scope':'left native control foundation, neutral source geometry preserved; other limbs/body/fingers frozen in this correction',
 'author_review':'pending','animation_export_game':'none'}
record['target_palm_rig_preheight']=list(rig.matrix_world.inverted()@bindings.inverse_height(Vector(record['desired_palm_world'])))
record['target_shaft_rig_preheight']=list(rig.matrix_world.inverted().to_3x3()@bindings.height_direction(Vector(record['desired_palm_world']),Vector(record['shaft_axis_world']),True))
(HERE/'calibration.json').write_text(json.dumps(record,indent=2))
print('## Lord R7 neutral calibration',json.dumps({'bone_matrices_error':setup['neutral_max_matrix_error'],'surface_error':max(v['max_neutral_surface_error_m'] or 0 for v in identity.values()),
 'hinge_axis':setup['neutral_hinge_axis_rig'],'profile':controls.profile(rig,setup),'skin':changed}),flush=True)
