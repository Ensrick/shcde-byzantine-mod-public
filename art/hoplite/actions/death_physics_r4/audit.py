"""Fresh reopen: protected asset data, fixed bones, sampled contacts and collapse bounds."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Quaternion
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import b1_common as b1
sys.path.insert(0,str(HERE))
import landing_metrics as lm
ac=b1.ac
KIND=sys.argv[sys.argv.index('--')+1]
record=json.loads((HERE/(KIND+'_build.json')).read_text())
bpy.ops.wm.open_mainfile(filepath=record['candidate']);rig=bpy.data.objects[b1.RIG]
ctx=b1.Ctx();action=rig.animation_data.action;ctx.detach();ref=lm.ready_world(ctx,b1,HERE/('death_'+KIND+'.json'));ac.play(rig,action)
def geom_hash(o):
 return hashlib.sha256(repr(([(tuple(v.co)) for v in o.data.vertices],[(tuple(p.vertices),p.material_index) for p in o.data.polygons],[m.name if m else None for m in o.data.materials])).encode()).hexdigest()
assert all(geom_hash(bpy.data.objects[n])==h for n,h in record['protected_geometry'].items())
assert all(abs(rig.data.bones[n].length-d['length'])<1e-7 and max(abs(a-b) for a,b in zip([v for row in rig.data.bones[n].matrix_local for v in row],d['matrix']))<1e-7 for n,d in record['rest'].items())
skinned=[bpy.data.objects[n] for n in record['protected_geometry'] if any(m.type=='ARMATURE' for m in bpy.data.objects[n].modifiers)]
body=skinned+[bpy.data.objects[b1.HELMET]]
contacts=[];joints=[];scaleerr=0;fingererr=0;settle=[];heads=[];landings=[];contact_landings=[];flex_samples=[];knee_support=[]
for t in [i/4 for i in range((82+30)*4+1)]:
 bpy.context.scene.frame_set(int(t),subframe=t-int(t))
 z=min(float(ac.world_mesh(o)[0][:,2].min()) for o in body)
 propz={n:float(ac.world_mesh(bpy.data.objects[n])[0][:,2].min()) for n in record['protected_geometry'] if n.endswith(('Hand_Spear','Forearm_Shield'))}
 contacts.append(dict(frame=t,body_clearance_m=z-b1.GROUND_Z,prop_clearance_m={n:v-b1.GROUND_Z for n,v in propz.items()}))
 for b in rig.pose.bones:scaleerr=max(scaleerr,max(abs(s-v) for s,v in zip(b.scale,record['saved_scales'][b.name])))
 for n,q in record['saved_fingers'].items():fingererr=max(fingererr,1-abs(rig.pose.bones[n].rotation_quaternion.dot(Quaternion(q))))
 bend={}
 for s in 'lr':
  for key,a,b in [('knee','thigh','calf'),('elbow','upperarm','lowerarm')]:
   p,c=rig.pose.bones[a+'_'+s],rig.pose.bones[b+'_'+s]
   bend[key+'_'+s]=math.degrees((p.tail-p.head).angle(c.tail-c.head))
 joints.append(dict(frame=t,**bend))
 heads.append(list(rig.matrix_world@rig.pose.bones['Head'].head))
 if 18<=t<=23:
  facing=lm.measure(rig,ref,KIND)
  knee_support.append(dict(frame=t,knee_heights_m={s:(rig.matrix_world@rig.pose.bones['calf_'+s].head).z-b1.GROUND_Z for s in 'lr'},head_height_m=heads[-1][2]-b1.GROUND_Z,torso_face_normal_z=facing['torso_face_normal'][2]))
 if t>=67:settle.append(heads[-1])
 if t>=10:
  m=lm.measure(rig,ref,KIND)
  flex_samples.append(dict(frame=t,fold_deg=m['pelvis_chest_fold_deg']))
  if abs(m['torso_face_normal'][2])>.7 and m['torso_center_height_m']<.4:contact_landings.append(dict(frame=t,**m))
  if t>=45:landings.append(dict(frame=t,**m))
minbody=min(r['body_clearance_m'] for r in contacts)
minprop=min(v for r in contacts for v in r['prop_clearance_m'].values())
maxknee=max(r['knee_'+s] for r in joints for s in 'lr');maxelbow=max(r['elbow_'+s] for r in joints for s in 'lr')
travel=max(math.dist(a,b) for a in heads for b in [heads[0]])
summary=dict(samples=len(contacts),protected_meshes=len(record['protected_geometry']),rest_bones=len(record['rest']),protected_fingers=len(record['saved_fingers']),
 scale_error=scaleerr,finger_dot_error=fingererr,min_body_clearance_m=minbody,min_prop_clearance_m=minprop,max_knee_bend_deg=maxknee,max_elbow_bend_deg=maxelbow,
 head_travel_from_start_m=travel,settle_head_extent_m=max(math.dist(a,settle[-1]) for a in settle),
 body_equipment_triangle_collision='not certified; physics body/prop contact disabled and reviewed visually',
 anatomical_wrist_twist='local proxy limits only; not anatomically calibrated certification',
 status='candidate; author review required',contact_samples=contacts,joint_samples=joints,
 max_knee_bend_frame=max(joints,key=lambda r:max(r['knee_l'],r['knee_r']))['frame'],
 max_elbow_bend_frame=max(joints,key=lambda r:max(r['elbow_l'],r['elbow_r']))['frame'])
summary['landed_samples']=len(landings)
summary['landed_under_torso_landmark_samples']=[dict(frame=m['frame'],landmarks=m['under_torso_landmarks']) for m in landings if m['under_torso_landmarks']]
summary['landed_max_flat_error_deg']=max(m['torso_flat_error_deg'] for m in landings)
summary['landed_max_pelvis_chest_fold_deg']=max(m['pelvis_chest_fold_deg'] for m in landings)
summary['landed_face_correct']=all(m['face_correct'] for m in landings)
summary['landed_max_ankle_above_knee_m']=max(m['landmarks']['ankle_'+s]['z_m']-m['landmarks']['knee_'+s]['z_m'] for m in landings for s in 'lr')
summary['landed_final']=landings[-1]
summary['contact_window_samples']=len(contact_landings)
summary['contact_window_under_torso_landmark_samples']=[dict(frame=m['frame'],landmarks=m['under_torso_landmarks']) for m in contact_landings if m['under_torso_landmarks']]
summary['motion_max_pelvis_chest_fold_deg']=max(m['fold_deg'] for m in flex_samples)
summary['motion_max_fold_frame']=max(flex_samples,key=lambda m:m['fold_deg'])['frame']
summary['motion_flex_samples']=flex_samples
summary['knee_support_samples']=knee_support
summary['knee_support_max_joint_height_m']=max(r['knee_heights_m'][s] for r in knee_support for s in 'lr')
summary['knee_support_min_head_height_m']=min(r['head_height_m'] for r in knee_support)
print('AUDIT_SUMMARY',json.dumps({k:v for k,v in summary.items() if k not in ('contact_samples','joint_samples','motion_flex_samples')}),flush=True)
assert scaleerr<1e-6 and fingererr<1e-5
assert travel<2.5,('Unstable ragdoll displacement',travel)
assert minbody>-.004,('Intermediate body floor penetration',minbody)
assert minprop>-.004,('Intermediate equipment floor penetration',minprop)
assert not summary['landed_under_torso_landmark_samples'],('Tucked limb landmarks',summary['landed_under_torso_landmark_samples'][:3])
assert contact_landings and not summary['contact_window_under_torso_landmark_samples'],('Contact tucked limb landmarks',summary['contact_window_under_torso_landmark_samples'][:3])
assert summary['landed_max_flat_error_deg']<8 and summary['landed_max_pelvis_chest_fold_deg']<15 and summary['landed_face_correct']
assert 5<summary['motion_max_pelvis_chest_fold_deg']<35, 'Torso must give without accordion folding'
assert summary['landed_max_ankle_above_knee_m']<.13, 'Lower legs must settle, not remain propped up'
assert maxknee<145, 'Knee flex must stay within the kneeling reference range'
assert len(knee_support)==21 and summary['knee_support_max_joint_height_m']<.14 and summary['knee_support_min_head_height_m']>.85, 'Knees must reach support before torso falls'
# Native sprites show discrete poses; also check every actual review phase at its source interpolation.
state=json.loads((HERE/('death_'+KIND+'_phases.json')).read_text());act=next(iter(state['actions'].values()))
bpy.ops.wm.open_mainfile(filepath=record['base']);ctx=b1.Ctx();ctx.turntable.animation_data_clear();ctx.turntable.rotation_euler.z=0;ctx.detach()
from mathutils import Vector,Matrix
native=[]
for i in range(24):
 pose={n:(Quaternion(act['rotation_quaternion'][n][i]),Vector(act['location'].get(n,[[0,0,0]]*24)[i])) for n in b1.BODY}
 b1.apply_pose(ctx,pose)
 for k,name in [('spear','Byzantine_Right_Hand_Spear'),('shield','Byzantine_Left_Forearm_Shield')]:
  row=state['meta']['props_armature_space_4x4_row_major'][k][i];bpy.data.objects[name].matrix_world=ctx.rig.matrix_world@Matrix([row[j:j+4] for j in range(0,16,4)])
 bpy.context.view_layer.update()
 native.append(dict(phase=i+1,body_clearance_m=min(float(ac.world_mesh(o)[0][:,2].min()) for o in ctx.skinned+[ctx.props[b1.HELMET]])-b1.GROUND_Z,
 prop_clearance_m=min(float(ac.world_mesh(bpy.data.objects[n])[0][:,2].min()) for n in ['Byzantine_Right_Hand_Spear','Byzantine_Left_Forearm_Shield'])-b1.GROUND_Z))
summary['native_phase_contacts']=native
summary['native_min_body_clearance_m']=min(r['body_clearance_m'] for r in native)
summary['native_min_prop_clearance_m']=min(r['prop_clearance_m'] for r in native)
assert summary['native_min_body_clearance_m']>-.004 and summary['native_min_prop_clearance_m']>-.004
(HERE/(KIND+'_audit.json')).write_text(json.dumps(summary,indent=2))
print('AUDIT',json.dumps({k:v for k,v in summary.items() if k not in ('contact_samples','joint_samples','native_phase_contacts','motion_flex_samples')}),flush=True)
