"""Single deliberate shield resettling gesture, current accepted fist/fitting protected."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_weighted_shield_idle_r4';S=R/'art/varangian/review/left_arm_connection_r1/candidate_e.blend';sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
ap=json.loads((H/'AUTHOR_FITTING_APPROVAL_2026-10-10.json').read_text());assert sha(S)==ap['source_sha256'];C=O/'candidate_a.blend';assert not C.exists();bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];base={b.name:b.matrix_basis.copy() for b in rig.pose.bones};modes={b.name:b.rotation_mode for b in rig.pose.bones};shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];chest0=rig.matrix_world@rig.pose.bones['spine_03'].matrix;hand0=rig.matrix_world@rig.pose.bones['hand_r'].matrix;mount=hand0.inverted()@weapon.matrix_world;chestobjects=[bpy.data.objects[n] for n in ['Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']];chestobjects += [o for o in bpy.data.objects if o.type=='MESH' and 'clasp' in o.name.lower() and not o.hide_render and o not in chestobjects];chestmounts={o.name:chest0.inverted()@o.matrix_world for o in chestobjects};s_mount=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@shield.matrix_world
assert shield.parent_type=='BONE' and shield.parent_bone=='lowerarm_l';original_cloth={o.name:{k.name:k.value for k in o.data.shape_keys.key_blocks} if o.data.shape_keys else {} for o in chestobjects};donor=json.loads((R/'art/varangian/review/danish_relaxed_idle_r1/donor_samples.json').read_text());assert sha(Path(donor['source']))==donor['source_sha256'];start=donor['rows'][0]['pose'];N=96
rig.animation_data_clear()
for o in [weapon]+chestobjects:o.animation_data_clear();o.rotation_mode='QUATERNION'
keys={};propkeys={o.name:{} for o in [weapon]+chestobjects};prev={};pprev={};observations=[]
def add(dst,path,val,f):
 for i,x in enumerate(val):dst.setdefault((path,i),[]).extend([f,float(x)])
def smooth(f,knots):
 for (a,x),(b,y) in zip(knots,knots[1:]):
  if a<=f<=b:
   t=(f-a)/(b-a);return x+(y-x)*t*t*(3-2*t)
 return 0.
def body_pose(name,f):
 t=f*75/N;rows=donor['rows']
 for a,b in zip(rows,rows[1:]):
  if a['frame']<=t<=b['frame']:
   q=Quaternion(a['pose'][name]['q']).slerp(Quaternion(b['pose'][name]['q']),(t-a['frame'])/(b['frame']-a['frame']));delta=Quaternion(start[name]['q']).inverted()@q;return Quaternion().slerp(delta,.65 if name.startswith('spine') else .35)
 return Quaternion()
def rotate(name,axis,degrees):
 bone=rig.pose.bones[name];bpy.context.view_layer.update();local=bone.matrix.to_3x3().inverted()@Vector(axis);bone.rotation_quaternion=bone.rotation_quaternion@Quaternion(local,math.radians(degrees))
for i in range(N*2+1):
 f=i/2
 for name,value in base.items():rig.pose.bones[name].matrix_basis=value
 for name in ['spine_01','spine_02','spine_03','neck_01','Head']:
  bone=rig.pose.bones[name];bone.rotation_quaternion=bone.rotation_quaternion@body_pose(name,f)
 hitch=smooth(f,[(0,0),(10,0),(18,-.10),(28,1),(34,.96),(44,.90),(66,.16),(78,0),(96,0)])
 support=smooth(f,[(0,0),(8,0),(15,.20),(26,1),(42,.9),(60,.35),(78,0),(96,0)])
 glance=smooth(f,[(0,0),(10,0),(22,1),(40,1),(58,0),(96,0)])
 # Small core support begins before the lift; actual elbow flex then carries the fitted shield.
 rotate('spine_01',(0,1,0),1.5*support);rotate('spine_02',(0,1,0),.8*support);rotate('spine_03',(0,0,1),1.5*support)
 rotate('clavicle_l',(1,0,0),.8*support);rotate('upperarm_l',(0,1,0),-4*support);rotate('upperarm_l',(1,0,0),-2.5*support);rotate('lowerarm_l',(1,0,0),-24*hitch)
 rotate('neck_01',(0,0,1),2*glance);rotate('Head',(0,0,1),4*glance);rotate('Head',(1,0,0),5*glance)
 if f in [0,N]:
  for name,value in base.items():rig.pose.bones[name].matrix_basis=value
 bpy.context.view_layer.update()
 for bone in rig.pose.bones:
  assert bone.rotation_mode==modes[bone.name]
  if bone.rotation_mode=='QUATERNION':
   q=bone.rotation_quaternion.copy();q.make_compatible(prev.get(bone.name,q));prev[bone.name]=q.copy();add(keys,f'pose.bones["{bone.name}"].rotation_quaternion',q,f)
  else:add(keys,f'pose.bones["{bone.name}"].rotation_euler',bone.rotation_euler,f)
  add(keys,f'pose.bones["{bone.name}"].location',bone.location,f);add(keys,f'pose.bones["{bone.name}"].scale',bone.scale,f)
 chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;targets={weapon.name:hand@mount};targets.update({name:chest@value for name,value in chestmounts.items()})
 for o in [weapon]+chestobjects:
  o.matrix_world=targets[o.name];bpy.context.view_layer.update();q=o.rotation_quaternion.copy();q.make_compatible(pprev.get(o.name,q));pprev[o.name]=q.copy()
  for path,val in [('location',o.location),('rotation_quaternion',q),('scale',o.scale)]:add(propkeys[o.name],path,val,f)
 wrist=rig.matrix_world@rig.pose.bones['hand_l'].head;elbow=rig.matrix_world@rig.pose.bones['lowerarm_l'].head;observations.append({'frame':f,'hitch':hitch,'support':support,'left_wrist_world':list(wrist),'left_elbow_world':list(elbow),'shield_world':list(shield.matrix_world.translation)})
 if i%48==0:print('SHIELD_WEIGHTED_BUILD',f,flush=True)
ac.play(rig,ac.write_keys('Varangian shield weighted adjustment R4',rig,keys))
for o in [weapon]+chestobjects:ac.play(o,ac.write_keys('Shield adjustment attached | '+o.name,o,propkeys[o.name]))
sc.frame_start=0;sc.frame_end=N;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=False)
(O/'build_receipt_a.json').write_text(json.dumps({'state':'SHIELD_WEIGHTED_A_PHASE_AND_COMPLETE_VALIDATION_PENDING','source':S.relative_to(R).as_posix(),'source_sha256':sha(S),'candidate':'candidate_a.blend','candidate_sha256':sha(C),'frames':[0,N],'fps':30,'duration_seconds':N/30,'observations':observations,'kinematic_chest_objects':list(chestmounts),'cloth':'Original fitted source cloak transported by actual chest; no fresh Cloth solve. Shape-key values untouched.','source_reference':'UAL1 Idle_Loop actual quiet spine/head deltas; UAL2 Idle_Shield_Loop re-inspected whole-arm coordination benchmark. Hitch/support timing locally authored, not direct human equipped retarget or physics.','limits':'Original right arm/local weapon mount, left hand/digits and all geometry/weights protected; validate saved half-frame actual fitted gear/body/grasp/feet/continuity before presentation.'},indent=2)+chr(10));print('WEIGHTED_SHIELD_A_SAVED',sha(C),flush=True)
