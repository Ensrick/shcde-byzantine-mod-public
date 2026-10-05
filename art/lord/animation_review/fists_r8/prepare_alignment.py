"""Calibrate grip targets from the restored native fists, not the open gloves."""
from pathlib import Path
R8_FILE=Path(__file__).resolve();p=R8_FILE.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(R8_FILE);HERE=R8_FILE.parent;ALIGNED=HERE/'aligned';ALIGNED.mkdir(exist_ok=True)
assert sha(bpy.data.filepath)==json.loads((HERE/'manifest.json').read_text())['candidate_sha256']
source_file=bpy.data.filepath
# Local copies protect the frozen R7 recipe. Its 35-degree pronation proxy was
# calibrated to a replacement glove, not this native fist. Use the isolated
# full forearm articulation envelope here, while retaining the tighter wrist,
# positive hinge, no stretch, whole-arm profile and visual/skin checks.
text=(HERE.parent/'arm_foundation_r7/controls.py').read_text()
left=text.replace('PREFIX=\'LORD_R7_\'','PREFIX=\'LORD_R7_\'').replace('-35','-90').replace('35,0','90,0')
(ALIGNED/'left_controls.py').write_text(left)
import re
right=re.sub(r'\b(upperarm|lowerarm|hand|index_01|pinky_01)_([lr])\b',lambda m:m[1]+('_r' if m[2]=='l' else '_l'),left).replace("PREFIX='LORD_R7_'","PREFIX='LORD_R8_R_'")
right=right.replace('forward=left.cross(up).normalized()','forward=-left.cross(up).normalized()')
right=right.replace("BOUNDS={'Shoulder':((-25,-25,-25),(40,25,15))", "BOUNDS={'Shoulder':((-25,-50,-25),(60,50,25))")
right=right.replace("d=measure(rig,setup);p=setup['guard_profile']", "d=measure(rig,setup);p=setup['guard_profile']\n print('## Right evaluated guard profile',d,flush=True)")
(ALIGNED/'right_controls.py').write_text(right)
sys.path.insert(0,str(ALIGNED));import left_controls as lc,right_controls as rc
left_setup=json.loads((HERE.parent/'arm_foundation_r7/calibration.json').read_text())['setup']
fp=rig.pose.bones[left_setup['names']['Forearm']].constraints[lc.ROT]
fp.min_y=-math.pi/2;fp.max_y=math.pi/2
# Return native left controls to their source neutral; source fists are intact.
for key in ['Shoulder','Elbow','Forearm','Wrist']:rig.pose.bones[left_setup['names'][key]].matrix_basis=Matrix.Identity(4)
for n in ['upperarm_r','lowerarm_r','hand_r']:rig.pose.bones[n].matrix_basis=Matrix(BASE['protected']['joints'][n])
draft=rig.animation_data.action.copy();draft.name='Lord_R8_Native_Fist_Alignment';draft.use_fake_user=True;ac.play(rig,draft)
for fc in list(ac.channelbag(draft).fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in list(left_setup['names'].values())+['upperarm_r','lowerarm_r','hand_r']):ac.channelbag(draft).fcurves.remove(fc)
bpy.context.view_layer.update()
# The target uses the actual native knuckle direction. Its source neutral
# reference is the preserved fist/forearm relationship, not a guessed bone +Y.
def native_forward(side):
 hand=rig.pose.bones['hand_'+side]
 K=sum((rig.pose.bones[d+'_01_'+side].head for d in ['index','middle','ring']),Vector())/3
 return hand.matrix.to_3x3().inverted()@(K-hand.head).normalized()
left_setup['glove_long_hand_local']=list(native_forward('l'))
before={n:gk.world_mesh(bpy.data.objects[n])[0] for n in ['Male_Peasant_Arms','Lord_Varangian_Bracer_R','Lord_Guard_R3_Bound_Sleeve_R','Lord_Nordwar_Glove_R']}
right_setup=rc.install(rig,native_forward('r'))
# Native right forearm helper receives existing lower-arm weights, with the
# same neutral-bind identity safeguard as R7. Original finger weights stay.
changed={};lo=rig.data.bones['lowerarm_r'];a=lo.head_local;b=lo.tail_local;direction=(b-a).normalized()
for obj in bpy.data.objects:
 if obj.type!='MESH' or not any(m.type=='ARMATURE' and m.object==rig for m in obj.modifiers):continue
 group=obj.vertex_groups.get('lowerarm_r')
 if group is None:continue
 selected=[(v.index,next((g.weight for g in v.groups if g.group==group.index),0)) for v in obj.data.vertices]
 selected=[(i,w) for i,w in selected if w>1e-7]
 if not selected:continue
 original=[[(g.group,g.weight) for g in v.groups] for v in obj.data.vertices];old_idx=group.index
 obj.data=obj.data.copy();group=obj.vertex_groups['lowerarm_r'];assert group.index==old_idx
 new=obj.vertex_groups.new(name=right_setup['names']['TwistSkin']);attr=obj.data.attributes.get('Lord_guard_preheight_bind_position');tr=rig.matrix_world.inverted()@obj.matrix_world
 for i,w in selected:
  q=attr.data[i].vector if attr else obj.data.vertices[i].co
  t=1.0 if obj.name=='Lord_Varangian_Bracer_R' else float(np.clip(((tr@q-a).dot(direction)/(b-a).length-.25)/.55,0,1))
  if obj.name!='Lord_Varangian_Bracer_R':t=t*t*(3-2*t)
  group.add([i],w*(1-t),'REPLACE');new.add([i],w*t,'REPLACE')
 for v,old in zip(obj.data.vertices,original):
  now={g.group:g.weight for g in v.groups};now[old_idx]=now.get(old_idx,0)+now.pop(new.index,0)
  assert max((abs(now.get(k,0)-dict(old).get(k,0)) for k in set(now)|set(dict(old))),default=0)<2e-6
 changed[obj.name]=len(selected)
rig.data.update_tag();rig.update_tag(refresh={'DATA'});bpy.context.view_layer.update()
identity={n:float(np.max(np.abs(co-gk.world_mesh(bpy.data.objects[n])[0]))) for n,co in before.items()}
assert max(identity.values())<5e-6,identity
lc.validate(rig,left_setup);rc.validate(rig,right_setup)
# Profiles are checked again on the final fit. Neutral native wrist readings
# are recorded; the hand's 3D orientation is not its finger pose.
arms=bpy.data.objects['Male_Peasant_Arms'];co,_=gk.world_mesh(arms);names={g.index:g.name for g in arms.vertex_groups};cals={}
from mathutils.bvhtree import BVHTree
for side,setup in [('l',left_setup),('r',right_setup)]:
 hand=rig.pose.bones['hand_'+side];inv=(rig.matrix_world@hand.matrix).inverted()
 indices=[v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if names[g.group].endswith('_'+side) and names[g.group].startswith(('hand_','thumb_','index_','middle_','ring_','pinky_')))>.9]
 local=np.array([list(inv@bindings.inverse_height(Vector(v))) for v in co]);keep=set(indices)
 faces=[list(p.vertices) for p in arms.data.polygons if set(p.vertices)<=keep]
 tree=BVHTree.FromPolygons(local.tolist(),faces,all_triangles=False)
 row=(rig.pose.bones['index_01_'+side].head-rig.pose.bones['pinky_01_'+side].head).normalized()
 axis=(hand.matrix.to_3x3().inverted()@row).normalized()
 long=Vector(setup['glove_long_hand_local']).normalized();long-=axis*long.dot(axis);long.normalize();normal=axis.cross(long).normalized()
 root=sum((inv@(rig.matrix_world@rig.pose.bones[d+'_01_'+side].head) for d in ['index','middle','ring','pinky']),Vector())/4
 best=None
 # Require a real enclosed channel in the source fist. An empty point outside
 # the hand is penalized for its missing radial ray hits.
 for u in np.linspace(-.01,.030,17):
  for v in np.linspace(-.045,.045,37):
   point=root+long*float(u)+normal*float(v);gaps=[];missing=0
   for level in [-.024,0,.024]:
    centre=point+axis*level
    for theta in np.linspace(0,2*math.pi,16,endpoint=False):
     radial=long*math.cos(theta)+normal*math.sin(theta)
     hit=tree.ray_cast(centre,radial,.06)
     if hit[0] is None:missing+=1
     else:gaps.append(hit[3])
   score=missing*.002+sum((max(0,.011-g)**2*4+min(.03,abs(g-.014))**2) for g in gaps)
   if len(gaps)<32:score+=1
   if best is None or score<best[0]:best=(score,point,missing,gaps)
 assert best[2]<16,('no native fist cavity found',side,best[:3])
 # Independent FK calibration, preserving the original finger relationship.
 bone_names=set(setup['names'].values())|{'upperarm_'+side,'lowerarm_'+side,'hand_'+side}
 bones={n:{'rest':[list(r) for r in rig.data.bones[n].matrix_local],'parent':rig.data.bones[n].parent.name,
 'basis':[list(r) for r in rig.pose.bones[n].matrix_basis]} for n in bone_names}
 parents={d['parent'] for d in bones.values() if d['parent'] not in bones}
 target=Vector(json.loads((HERE.parent/'guard_r5_tilted/manifest.json').read_text())['palms'][side]['target_palm_world_m'])
 shaft=Vector(json.loads((HERE.parent/'guard_r5_tilted/manifest.json').read_text())['shaft_axis_world'])
 cals[side]={'setup':setup,'bones':bones,'fixed_parent_pose':{n:[list(r) for r in rig.pose.bones[n].matrix] for n in parents},
 'palm_hand_local_m':list(best[1]),'palm_axes':{'long_hand_local':setup['glove_long_hand_local'],'width_hand_local':list(axis)},
 'target_palm_rig_preheight':list(rig.matrix_world.inverted()@bindings.inverse_height(target)),
 'target_shaft_rig_preheight':list(rig.matrix_world.inverted().to_3x3()@bindings.height_direction(target,shaft,True)),
 'desired_palm_world':list(target),'shaft_axis_world':list(shaft),'native_cavity':{'score':best[0],'missing_rays':best[2],
 'minimum_ray_clearance_m':min(best[3]),'median_ray_clearance_m':float(np.median(best[3]))},
 'rig_world':[list(r) for r in rig.matrix_world]}
 print('## Native fist cavity',side,json.dumps(cals[side]['native_cavity']),flush=True)
target=ALIGNED/'Lord_R8_Native_Fist_Neutral.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
(ALIGNED/'calibration.json').write_text(json.dumps({'arms':cals,'neutral_sha256':sha(target),'source_sha256':sha(source_file),
 'scripts_sha256':{str(p):sha(p) for p in [Path(__file__),ALIGNED/'left_controls.py',ALIGNED/'right_controls.py']},
 'right_weight_transfer':changed,'right_neutral_identity':identity,'author_review':'pending'},indent=2))
print('## Native fist calibration saved',flush=True)
