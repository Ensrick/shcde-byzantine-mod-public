"""Separate full current Lord death, with only measured action-floor corrections.

Run only under the root's exclusive native grant. This produces an UNACCEPTED
body/equipment actor, not a cloth bake, render, installation or author approval.
Original model, current fists/neutral wrists/native bounds and all188 actions
are protected by the unchanged complete canonical signature collector.
"""
from pathlib import Path
import bpy, sys, json, hashlib, math, gc
import numpy as np
from mathutils import Matrix, Quaternion
from mathutils.bvhtree import BVHTree

OWN=Path(__file__).resolve().parent
REPO=Path('${REPO_FWD}')
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
SOURCE_SHA='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
DEATH=Path('D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend')
DEATH_SHA='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
SAMPLES=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz')
ARGS=sys.argv[sys.argv.index('--')+1:]
assert len(ARGS)==2, 'Explicit output receipt and native scene directories required'
OUT,NATIVE=map(Path,ARGS)
sys.path[:0]=[str(OWN),str(OWN.parent),str(OWN.parent.parent/'existing_actions'),str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/skirt_restore_r29'),str(REPO/'art/lord/varangian_base/arm_reset_r26'),str(REPO/'art/lord/varangian_base/carry_skirt_r28')]
import anim_cookbook as ac, gear_kit as gk, model_signature as ms
from guard import source_guard
from clavicle_guard import check_clavicles
from arm_model import ArmModel
from build_v3 import constraint_seal
from retime_body_v2 import verify_and_retime, capture, curves
from critical_surfaces_v3 import CriticalSurfaces, regression as critical_regression

def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def checkpoint(name,row):
    with (OUT/name).open('a',encoding='utf-8') as f:f.write(json.dumps(row,allow_nan=False)+'\n');f.flush()
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def stage(name,**kwargs):print('R39 CURRENT DEATH V3',name,json.dumps(kwargs),flush=True)
def array(v):return np.asarray(v,dtype=float)
def pose(rig):
    return {p.name:dict(mode=p.rotation_mode,location=list(p.location),scale=list(p.scale),q=list(p.rotation_quaternion),e=list(p.rotation_euler)) for p in rig.pose.bones}
def restore_pose(rig,values):
    for name,v in values.items():
        p=rig.pose.bones[name];require(p.rotation_mode==v['mode'],'Native mode drift '+name)
        p.location=v['location'];p.scale=v['scale']
        if p.rotation_mode=='QUATERNION':p.rotation_quaternion=v['q']
        else:p.rotation_euler=v['e']
def binding(ob):
    return dict(parent=ob.parent.name if ob.parent else None,parent_type=ob.parent_type,parent_bone=ob.parent_bone,inverse=array(ob.matrix_parent_inverse).tolist(),mode=ob.rotation_mode)
def stable_seals():
    return {o.name:dict(rest=ms.digest([(b.name,b.parent.name if b.parent else None,ms.matrix(b.matrix_local),b.inherit_scale,b.use_inherit_rotation,b.use_deform) for b in o.data.bones]),constraints=constraint_seal(o)) for o in bpy.data.objects if o.type=='ARMATURE'}
def mix(a,b,t):
    ma,mb=Matrix(a.tolist()),Matrix(b.tolist());la,qa,sa=ma.decompose();lb,qb,sb=mb.decompose();qb.make_compatible(qa)
    return Matrix.LocRotScale(la.lerp(lb,t),qa.slerp(qb,t),sa.lerp(sb,t))
def key(storage,path,values,t):
    for i,v in enumerate(values):storage.setdefault((path,i),[]).extend([float(t),float(v)])
def replace_curve(bag,path,index,values):
    old=bag.fcurves.find(path,index=index);require(old is not None,'Source curve absent '+str((path,index)))
    bag.fcurves.remove(old);fc=bag.fcurves.new(path,index=index);fc.keyframe_points.add(len(values))
    co=np.column_stack([FRAMES,values]).ravel();fc.keyframe_points.foreach_set('co',co)
    ipo=bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items['LINEAR'].value
    fc.keyframe_points.foreach_set('interpolation',[ipo]*len(values));fc.extrapolation='CONSTANT';fc.update()

require(Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==SOURCE_SHA and sha(DEATH)==DEATH_SHA,'Exact current and old death sources required')
freeze=load(OWN/'DEATH_BUILD_V3_FREEZE.json')
for p,h in freeze['dependencies'].items():require(sha(p)==h,'Frozen input changed '+p)
OUT.mkdir(parents=True,exist_ok=False);NATIVE.mkdir(parents=True,exist_ok=False)
FRAMES=np.arange(0,324.01,.5)
source_samples=dict(np.load(SAMPLES,allow_pickle=False))
held_plan=dict(np.load(WORK/'complete_plan_v4/PLAN.npz',allow_pickle=False))
arm_plan=dict(np.load(WORK/'floor_global_v2/PLAN.npz',allow_pickle=False))
heights=dict(np.load(WORK/'floor_heights_v1/HEIGHTS.npz',allow_pickle=False))
cervical=dict(np.load(WORK/'cervical_floor_plan_v4/CERVICAL_PLAN.npz',allow_pickle=False))
require(np.array_equal(heights['native_half_frames'],FRAMES),'Complete measured649 floor envelopes required')
require(arm_plan['controls'].shape==(325,12) and np.array_equal(arm_plan['native_frames'],np.arange(325)),'Complete global arm curve required')
require(np.array_equal(arm_plan['controls'][:49],held_plan['controls'][:49]),'Held arm prefix changed')
require(np.max(abs(np.diff(arm_plan['controls'],axis=0)))<=math.radians(2.5)+1e-9,'Original temporal cap changed')
require(heights['root_z'].min()>=0 and heights['root_z'].max()<.025,'Declared torso-only root cap')
require(np.array_equal(heights['mace_z'][:97],np.zeros(97)),'Held mace separate lift changed')
require(cervical['negative_x_each'].shape==(325,) and cervical['negative_x_each'].max()<=math.radians(15),'Declared coordinated cervical cap')
with SAMPLES.with_suffix('.json').open(encoding='utf-8') as f:meta=json.loads(f.read(180000).split(',\n  "animated_objects":')[0]+'}')
bone_names=meta['bones'];require(len(bone_names)==83,'Source full-body schema changed')
scene=bpy.context.scene;scene.frame_set(240);bpy.context.view_layer.update()
body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];raw=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
reset=load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json');profile=json.loads(arms['R28_CLAVICLE_PROFILE'])
model=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),reset,load(REPO/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json'))
source_guard(arms,raw,reset);check_clavicles(arms,profile)
require(np.max(abs(np.array([arms.pose.bones[n].rotation_euler[a] for n,a in model.controls])-model.start))<1e-7,'Original current carry controls changed')
require(np.max(abs(array(body.matrix_world)[:3,:3]-np.eye(3)))<1e-7,'Root-local Z is not world Z')
require(body.data.bones['root'].parent is None and np.max(abs(array(body.data.bones['root'].matrix_local)-np.eye(4)))<1e-7,'Root source rest axis changed')
for b in body.data.bones:
    require(np.max(abs(array(b.matrix_local)-meta['rest'][b.name]['matrix']))<1e-7,'Original body source rest mismatch '+b.name)
    require((b.parent.name if b.parent else None)==meta['rest'][b.name]['parent'],'Original body source parent mismatch '+b.name)
require(np.max(abs(source_samples['world']-array(body.matrix_world)[None]))<1e-7,'Original body object world changed')
require(mace.rotation_mode=='QUATERNION','Original mace mode must remain quaternion')
require(not arms.animation_data or not arms.animation_data.action,'Current original arm already has action')
require(not mace.animation_data or not mace.animation_data.action,'Current original mace already has action')
original_states={o.name:pose(o) for o in bpy.data.objects if o.type=='ARMATURE'}
original_ad={o.name:dict(action=o.animation_data.action.name if o.animation_data and o.animation_data.action else None,slot=o.animation_data.action_slot.handle if o.animation_data and o.animation_data.action_slot else None,nla=[t.mute for t in o.animation_data.nla_tracks] if o.animation_data else []) for o in (body,arms,mace)}
mace_channels=dict(location=list(mace.location),scale=list(mace.scale),q=list(mace.rotation_quaternion),e=list(mace.rotation_euler));mace_binding=binding(mace)
seals=stable_seals();initial_actions=set(bpy.data.actions)
initial_assets={k:set(getattr(bpy.data,k)) for k in ('objects','meshes','materials','armatures','images','node_groups')}
fists={o.name:{p.name:array(p.matrix_basis).copy() for p in o.pose.bones if any(s in p.name for s in ('thumb_','index_','middle_','ring_','pinky_'))} for o in (body,arms)}
require(all(len(v)==40 for v in fists.values()),'Original closed fist coverage absent')
palm={s:Matrix(model.palms[s].tolist()) for s in ('l','r')}
original_right_mount=array((arms.matrix_world@arms.pose.bones['hand_r'].matrix).inverted()@mace.matrix_world)
original_grasp=array((arms.matrix_world@arms.pose.bones['hand_r'].matrix@palm['r']).inverted()@(arms.matrix_world@arms.pose.bones['hand_l'].matrix@palm['l']))
require(np.max(abs(original_grasp-held_plan['original_relative_grasp']))<2e-5,'Original complete grasp authority changed')
stage('canonical source signature begin')
protected=ms.signature();gc.collect();write(OUT/'ORIGINAL_SIGNATURE.json',protected)
require(len(protected['actions'])==188 and len(protected['meshes'])==103 and len(protected['materials'])==71 and len(protected['armatures'])==4,'Original authority inventory changed')
stage('canonical source signature complete')
write(OUT/'ORIGINAL_POSE_AND_BINDINGS.json',dict(armature_states=original_states,animation_data=original_ad,mace_channels=mace_channels,mace_binding=mace_binding,stable_seals=seals,original_fists={n:{b:v.tolist() for b,v in values.items()} for n,values in fists.items()},main_bone_names=bone_names,arm_bone_names=[p.name for p in arms.pose.bones],original_right_mount=original_right_mount.tolist(),original_grasp=original_grasp.tolist()))
ground,_=gk.world_mesh(bpy.data.objects['Ground']);require(len(ground)>0 and np.ptp(ground[:,2])<1e-5,'Actual Ground authority absent')
floor=float(ground[:,2].min());require(abs(floor+.004000000189989805)<1e-7,'Actual current floor changed')
typed=load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json');source_roles={o['name']:o for o in typed['objects']}
write(OUT/'CRITICAL_NATIVE_REGRESSION.json',critical_regression())
critical_checker=CriticalSurfaces(bpy.data.objects['Lord_R30_Original_Closed_Hands'],typed['objects'])
visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground' and not any(m.type=='CLOTH' for m in o.modifiers)]
body_targets=['Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R14_Belt','Lord_R12_Articulated_Lamellar_Skirt','Male_Peasant_Legs','Lord_R17_Neck_and_Upper_Chest_Guard']
arm_targets=[o['name'] for o in typed['objects'] if o['role']=='arm_or_hand']
head_targets=[o['name'] for o in typed['objects'] if o['role']=='head_or_helmet']
contact_pairs=[(a,b) for a in arm_targets+head_targets+['Lord_Mace'] for b in body_targets if a!=b]
contact_phases={0.,42.,48.,60.,90.,92.,106.,137.,149.,169.,170.,186.,208.,264.,324.}

with bpy.data.libraries.load(str(DEATH),link=False) as (src,dst):
    require('Varangian_Danish_Forward_Fall_R4' in src.actions,'Original complete fall action absent')
    dst.actions=['Varangian_Danish_Forward_Fall_R4']
imported=dst.actions[0];require(imported not in initial_actions,'Imported action identity changed')
for k,values in initial_assets.items():require(set(getattr(bpy.data,k))==values,'Action import added model assets '+k)
reference=imported.copy();reference.name='Lord_R39_Melee_Death_Source_At60Hz';reference.use_fake_user=True
clock=verify_and_retime(imported,reference,FRAMES.tolist());write(OUT/'CLOCK.json',clock)
original_curve_capture=capture(reference)
actor=reference.copy();actor.name='Lord_R39_Melee_Death_Body_Floor_V3';actor.use_fake_user=True
reference_curves={(fc.data_path,fc.array_index):fc for fc in curves(reference)}
bag=ac.channelbag(actor)
root_path='pose.bones["root"].location'
root_values=np.array([reference_curves[root_path,2].evaluate(float(t)) for t in FRAMES])+heights['root_z']
replace_curve(bag,root_path,2,root_values)
allowed={(root_path,2)}
for name in ('neck_01','Head'):
    require(body.pose.bones[name].rotation_mode=='QUATERNION','Original cervical mode changed '+name)
    path='pose.bones["'+name+'"].rotation_quaternion';values=[];previous=None
    for frame in FRAMES:
        q=Quaternion(tuple(reference_curves[path,k].evaluate(float(frame)) for k in range(4)))
        offset=float(np.interp(frame,np.arange(325),cervical['negative_x_each']))
        q=q@Quaternion((1,0,0),-offset)
        if previous is not None:q.make_compatible(previous)
        previous=q.copy();values.append(list(q))
    for k in range(4):replace_curve(bag,path,k,np.array(values)[:,k]);allowed.add((path,k))
actual_capture=capture(actor)
unchanged_before=[r for r in original_curve_capture if (r['path'],r['index']) not in allowed]
unchanged_after=[r for r in actual_capture if (r['path'],r['index']) not in allowed]
require(unchanged_before==unchanged_after,'Undeclared complete body curves changed')
require(len(unchanged_before)==793,'Exactly793 original curves must remain exact retimed copies')
write(OUT/'BODY_POLICY.json',dict(status='PASS exact original retime plus nine declared action channels',allowed_channels=sorted(allowed),unchanged_curves=793,unchanged_capture_sha256=ms.digest(unchanged_before),original_source_capture_sha256=clock['source_capture_sha256'],retimed_source_capture_sha256=clock['retimed_capture_sha256'],root_world_axis_proved=True,root_maximum_m=float(heights['root_z'].max()),cervical_max_each_deg=math.degrees(float(cervical['negative_x_each'].max()))))
body.animation_data.action=None
for i,name in enumerate(bone_names):body.pose.bones[name].matrix_basis=Matrix(source_samples['basis'][0,i].tolist())
ac.play(body,actor)
for o in (arms,mace):
    ad=o.animation_data_create();ad.action=None
    for track in ad.nla_tracks:track.mute=True
arm_keys={}
for (name,axis),k in zip(model.controls,range(12)):
    arm_keys[f'pose.bones["{name}"].rotation_euler',axis]=np.column_stack([FRAMES,np.interp(FRAMES,np.arange(325),arm_plan['controls'][:,k])]).ravel().tolist()
arm_action=ac.write_keys('Lord_R39_Melee_Death_Arms_Floor_V3',arms,arm_keys);arm_action.use_fake_user=True
new_names=[reference.name,actor.name,arm_action.name]
mace_keys={};previous_q=None;rows=[];observed=[];empty_records=[];original_fk={};source_basis_half=[];body_native=[];arm_native=[];arm_world_native=[];mace_world_native=[];expected_mace_half=[]
previous_controls=None;previous_arm_basis=None;previous_cervical=None;temporal_rows=[]

def restore_mace():
    mace.location=mace_channels['location'];mace.scale=mace_channels['scale'];mace.rotation_quaternion=mace_channels['q']
def expected_mace(t):
    if t<=48:
        # Held half-frame motion is native source Bezier + current FK, not a
        # world LRS interpolation of integer observations. Keep the original
        # actual hand mount as its authority while that grip is required.
        return arms.matrix_world@arms.pose.bones['hand_r'].matrix@Matrix(original_right_mount.tolist())
    i=int(t);j=min(i+1,324);alpha=float(t%1)
    result=mix(held_plan['desired_mace_world'][i],held_plan['desired_mace_world'][j],alpha)
    # The original release bridge inherits the body's small root adjustment until
    # free release. Independent world-Z weapon grounding begins after grip release.
    release=np.clip((t-48)/12,0,1)
    result.translation.z+=float(heights['mace_z'][int(t*2)]+heights['root_z'][int(t*2)]*(1-release))
    return result
def source_basis_at(t):
    # Evaluate the actual exact copied native source action, not guessed Euler
    # or quarter-frame world interpolation. Return before the corrected pose.
    ac.play(body,reference);scene.frame_set(int(t),subframe=float(t%1));bpy.context.view_layer.update()
    bases=np.array([array(body.pose.bones[n].matrix_basis).copy() for n in bone_names])
    if t%1==0:
        e=float(np.max(abs(np.array([array(body.pose.bones[n].matrix) for n in bone_names])-source_samples['pose'][int(t)])))
        require(e<2e-5,'Original source full-body reproduction changed '+str((t,e)))
    ac.play(body,actor);scene.frame_set(int(t),subframe=float(t%1));bpy.context.view_layer.update()
    return bases
def check(t,source_bases):
    global previous_controls,previous_arm_basis,previous_cervical
    guard=source_guard(arms,raw,reset);check_clavicles(arms,profile)
    require(binding(mace)==mace_binding,'Original mace parent/inverse/mode changed')
    require(stable_seals()==seals,'Original rest/constraints changed')
    for rig in (body,arms):
        for name,value in fists[rig.name].items():require(np.max(abs(array(rig.pose.bones[name].matrix_basis)-value))<2e-6,'Original closed fist changed '+name)
    actual_basis=np.array([array(body.pose.bones[n].matrix_basis) for n in bone_names]);expected_basis=source_bases.copy()
    ri=bone_names.index('root');expected_basis[ri,2,3]+=heights['root_z'][int(t*2)]
    for name in ('neck_01','Head'):
        i=bone_names.index(name);offset=float(np.interp(t,np.arange(325),cervical['negative_x_each']))
        expected_basis[i]=array(Matrix(source_bases[i].tolist())@Quaternion((1,0,0),-offset).to_matrix().to_4x4())
    body_error=float(np.max(abs(actual_basis-expected_basis)));require(body_error<2e-6,'Declared original body-basis policy failed '+str((t,body_error)))
    actual_controls=np.array([arms.pose.bones[n].rotation_euler[a] for n,a in model.controls]);planned=np.array([np.interp(t,np.arange(325),arm_plan['controls'][:,k]) for k in range(12)])
    require(np.max(abs(actual_controls-planned))<2e-6,'Original arm plan native readback changed')
    require(np.all(actual_controls>=model.lo-1e-7) and np.all(actual_controls<=model.hi+1e-7),'Original bounds fail')
    actual_arm_basis=np.array([array(p.matrix_basis) for p in arms.pose.bones])
    cervical_basis={n:body.pose.bones[n].matrix_basis.to_quaternion() for n in ('neck_01','Head')}
    if previous_controls is not None:
        # Original2.5deg per60Hz control cap, now observed on every120Hz native
        # half frame. Joint quaternion cap is retained from protected R16 style
        # sampling; current native R26 bounds/wrists remain the rig authority.
        control_step=math.degrees(float(np.max(abs(actual_controls-previous_controls))))
        require(control_step<=1.25+2e-5,'Actual half-frame native control step exceeds original cap')
        angles=[]
        for now,before in zip(actual_arm_basis,previous_arm_basis):
            a=Matrix(now.tolist()).to_quaternion();b=Matrix(before.tolist()).to_quaternion();q=a.rotation_difference(b);angles.append(min(math.degrees(q.angle),360-math.degrees(q.angle)))
        joint_step=max(angles);require(joint_step<=5+2e-5,'Actual half-frame arm joint discontinuity')
        cervical_steps={n:min(math.degrees(q.rotation_difference(previous_cervical[n]).angle),360-math.degrees(q.rotation_difference(previous_cervical[n]).angle)) for n,q in cervical_basis.items()}
        temporal_rows.append(dict(native_frame=t,maximum_control_step_deg=control_step,maximum_arm_local_joint_step_deg=joint_step,combined_source_and_offset_cervical_joint_step_deg=cervical_steps))
    previous_controls=actual_controls.copy();previous_arm_basis=actual_arm_basis;previous_cervical={n:q.copy() for n,q in cervical_basis.items()}
    right=arms.matrix_world@arms.pose.bones['hand_r'].matrix@palm['r'];left=arms.matrix_world@arms.pose.bones['hand_l'].matrix@palm['l']
    grasp_error=float(np.max(abs(array(right.inverted()@left)-original_grasp)))
    if t<=42:require(grasp_error<2e-5,'Required paired actual grasp changed')
    mount_error=float(np.max(abs(array((arms.matrix_world@arms.pose.bones['hand_r'].matrix).inverted()@mace.matrix_world)-original_right_mount)))
    if t<=48:require(mount_error<3e-6,'Required original right-hand mount changed')
    wanted=expected_mace(t);mace_error=float(np.max(abs(array(mace.matrix_world)-array(wanted))))
    require(mace_error<2e-5,'Declared original held/released mace path changed '+str((t,mace_error)))
    surfaces={};floor_rows=[];bad=[];minimum=math.inf
    for o in visible:
        vertices,triangles=gk.world_mesh(o)
        if not len(vertices) or not len(triangles):
            require(not source_roles.get(o.name,{}).get('world_vertices',0),'Original nonempty component disappeared '+o.name)
            require(o.name in ('Male_Peasant_Feet','Varangian_Armour_Torso'),'Unexpected empty physical component '+o.name)
            empty_records.append(dict(native_frame=t,name=o.name,raw_vertices=len(o.data.vertices),status='PRESERVATION_ONLY empty original cutout; no physical pass'));continue
        require(np.isfinite(vertices).all(),'Nonfinite actual visible geometry '+o.name)
        surfaces[o.name]=(vertices,triangles);vertex=int(np.argmin(vertices[:,2]));minimum=min(minimum,float(vertices[vertex,2]))
        item=dict(name=o.name,min_z=float(vertices[vertex,2]),minimum_vertex=vertex,minimum_world=vertices[vertex].tolist(),below_floor_mm=max(0,floor-float(vertices[vertex,2]))*1000,below_unchanged3mm_count=int(np.count_nonzero(vertices[:,2]<floor-.003)))
        if item['below_unchanged3mm_count']:bad.append(item)
        floor_rows.append(item)
    require('Lord_Mace' in surfaces and len(surfaces)>20,'Required actual physical actor role-set absent')
    critical=critical_checker.observe(surfaces,t)
    checkpoint('CRITICAL_PHASES.jsonl',critical)
    # Preserve the original measured 3mm guard. Additionally disclose, rather
    # than silently widen, the stronger planning1mm goal against native surfaces.
    row=dict(native_frame=t,source_phase=t/2,body_policy_matrix_error=body_error,source_guard=guard,clavicle_guard=True,original_fists=True,paired_grasp_error=grasp_error,left_grip_required=t<=42,right_grip_required=t<=48,right_mount_error=mount_error,mace_world_error=mace_error,minimum_full_actor_clearance_m=minimum-floor,floor=floor_rows,floor_failures=bad)
    row['actual_all_phase_critical_surfaces']=critical
    checkpoint('PRE_KEY_PHASES.jsonl',row);rows.append(row)
    require(not critical['critical_crossings'] and not critical['containment_failures'],'Actual hand/full mace through current head/body '+str((t,critical['critical_crossings'],critical['containment_failures'])))
    require(not bad,'Actual current physical surface below unchanged floor guard '+str((t,bad)))
    if t in contact_phases:
        names={n for p in contact_pairs for n in p if n in surfaces};trees={n:BVHTree.FromPolygons(surfaces[n][0].tolist(),surfaces[n][1].tolist(),all_triangles=True) for n in names};contacts={}
        for a,b in contact_pairs:
            if a not in trees or b not in trees:continue
            pairs=trees[a].overlap(trees[b])
            if pairs:contacts[a+'/'+b]=dict(pair_count=len(pairs),first_pairs=[list(p) for p in pairs[:100]],arm_or_helmet_triangle_ids=sorted({int(i) for i,j in pairs}),body_triangle_ids=sorted({int(j) for i,j in pairs}))
        observation=dict(native_frame=t,contacts=contacts,status='ACTUAL triangle observations; no source-contact waiver or visual acceptance')
        checkpoint('CONTACTS.jsonl',observation);observed.append(observation)
    return surfaces

try:
    stage('complete native649 pre-key source/fists/grip/floor checks begin')
    for t in FRAMES:
        t=float(t);bases=source_basis_at(t);restore_mace();bpy.context.view_layer.update()
        if t>48:mace.matrix_world=expected_mace(t);bpy.context.view_layer.update()
        check(t,bases)
        key(mace_keys,'location',mace.location,t);key(mace_keys,'scale',mace.scale,t)
        q=mace.rotation_quaternion.copy()
        if previous_q is not None:q.make_compatible(previous_q)
        previous_q=q.copy();key(mace_keys,'rotation_quaternion',q,t)
        source_basis_half.append(bases);body_native.append(np.array([array(body.pose.bones[n].matrix) for n in bone_names]));arm_native.append(np.array([array(p.matrix) for p in arms.pose.bones]));arm_world_native.append(array(arms.matrix_world));mace_world_native.append(array(mace.matrix_world));expected_mace_half.append(array(expected_mace(t)))
        if t%60==0:stage('native phase complete',frame=t,minimum_clearance_m=rows[-1]['minimum_full_actor_clearance_m'])
    require(len(rows)==649,'Incomplete actual pre-key phase coverage')
    write(OUT/'NATIVE_TEMPORAL.json',dict(status='PASS all648 actual half-frame transitions within unchanged control/joint caps; combined cervical source+offset motion recorded',rows=temporal_rows,maximum_control_step_deg=max(r['maximum_control_step_deg'] for r in temporal_rows),maximum_arm_local_joint_step_deg=max(r['maximum_arm_local_joint_step_deg'] for r in temporal_rows),maximum_combined_cervical_step_deg={n:max(r['combined_source_and_offset_cervical_joint_step_deg'][n] for r in temporal_rows) for n in ('neck_01','Head')}))
    mace_action=ac.write_keys('Lord_R39_Melee_Death_Mace_Floor_V3',mace,mace_keys);mace_action.use_fake_user=True;new_names.append(mace_action.name)
    np.savez_compressed(OUT/'NATIVE_PRE_KEY.npz',frames=FRAMES,source_basis=np.array(source_basis_half),body_pose=np.array(body_native),arm_pose=np.array(arm_native),arm_world=np.array(arm_world_native),mace_world=np.array(mace_world_native),expected_mace_world=np.array(expected_mace_half))
    # Original188 actions are checked in normalized source state before save.
    # The production candidate is restored afterwards, with no source save.
    bpy.data.actions.remove(imported)
    scene.frame_set(240)
    for o in (body,arms,mace):
        ad=o.animation_data_create();old=original_ad[o.name];ad.action=bpy.data.actions[old['action']] if old['action'] else None
        if old['slot'] is not None:ad.action_slot=next(s for s in ad.action.slots if s.handle==old['slot'])
        for track,mute in zip(ad.nla_tracks,old['nla']):track.mute=mute
    for n,state in original_states.items():restore_pose(bpy.data.objects[n],state)
    restore_mace();bpy.context.view_layer.update()
    source_guard(arms,raw,reset);check_clavicles(arms,profile);require(stable_seals()==seals,'Original stable authority changed')
    stage('canonical unchanged188 action/model signature begin')
    actual=ms.signature();new_hashes={n:actual['actions'].pop(n) for n in new_names}
    require(actual==protected,'Original complete canonical model/action preservation failed '+str(ms.differences(protected,actual)))
    write(OUT/'PRESERVATION.json',dict(status='PASS exact complete original canonical signature; unchanged188actions/103meshes/71materials/4rigs',new_action_hashes=new_hashes,original_signature_sha256=sha(OUT/'ORIGINAL_SIGNATURE.json'),limits='Original collector recorded fields, not all possible RNA. No altered source data omitted.'))
    del actual;gc.collect()
    ac.play(body,actor);ac.play(arms,arm_action);ac.play(mace,mace_action)
    scene.frame_start=0;scene.frame_end=324;scene.render.fps=60;scene.render.fps_base=1
    scene.frame_set(0);bpy.context.view_layer.update()
    # Key assignment is checked at release/impact/recovery and terminal holds;
    # the separate saved replay must verify all649, not claim these as coverage.
    assigned=[]
    for t in sorted(contact_phases):
        scene.frame_set(int(t));bpy.context.view_layer.update();index=int(t*2)
        e=max(float(np.max(abs(np.array([array(body.pose.bones[n].matrix) for n in bone_names])-body_native[index]))),float(np.max(abs(array(mace.matrix_world)-mace_world_native[index]))))
        require(e<2e-5,'Assigned body/mace differs from actual pre-key proof '+str((t,e)));assigned.append(dict(frame=t,max_matrix_error=e))
    scene.frame_set(324);bpy.context.view_layer.update()
    terminal_body=np.array([array(body.pose.bones[n].matrix) for n in bone_names]);terminal_arms=np.array([array(p.matrix) for p in arms.pose.bones]);terminal_mace=array(mace.matrix_world);terminal_surfaces={o.name:gk.world_mesh(o)[0] for o in visible}
    holds=[]
    for t in (325,354,444):
        scene.frame_set(t);bpy.context.view_layer.update()
        e=max(float(np.max(abs(np.array([array(body.pose.bones[n].matrix) for n in bone_names])-terminal_body))),float(np.max(abs(np.array([array(p.matrix) for p in arms.pose.bones])-terminal_arms))),float(np.max(abs(array(mace.matrix_world)-terminal_mace))))
        surface_error=0.
        for o in visible:
            v=gk.world_mesh(o)[0];require(v.shape==terminal_surfaces[o.name].shape,'Corpse surface count drift '+o.name)
            if len(v):surface_error=max(surface_error,float(np.max(abs(v-terminal_surfaces[o.name]))))
        require(e<2e-6 and surface_error<2e-6,'Terminal actual body/weapon/equipment hold failed '+str((t,e,surface_error)))
        holds.append(dict(native_frame=t,max_matrix_error=e,max_surface_coordinate_drift_m=surface_error))
    write(OUT/'ASSIGNED_AND_HOLDS.json',dict(status='PASS actual assigned critical native poses and terminalholds; all649saved replay pending',assigned=assigned,holds=holds))
    scene.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
    candidate=NATIVE/'Lord_R39_Melee_Death_Floor_V3.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    write(OUT/'RESULT.json',dict(status='UNACCEPTED complete native diagnostic death actor; saved649replay/contact classification/fresh cape/visual author review pending',candidate=str(candidate),candidate_sha256=sha(candidate),source=str(SOURCE),source_sha256=SOURCE_SHA,death_source=str(DEATH),death_source_sha256=DEATH_SHA,frame_start=0,frame_end=324,fps=60,fps_base=1,loop=False,duration_seconds=5.4,new_actions=new_names,action_hashes=new_hashes,native_pre_key_frames=649,pre_key_receipt_sha256=sha(OUT/'PRE_KEY_PHASES.jsonl'),native_pre_key_packet_sha256=sha(OUT/'NATIVE_PRE_KEY.npz'),original_complete_canonical_signature_passed=True,actual_all_phase_critical_surface_checks=649,critical_containment_unsupported_phase_count=sum(bool(r['actual_all_phase_critical_surfaces']['containment_unsupported']) for r in rows),critical_geometry_not_silently_treated_as_cleared=True,unchanged_body_curves=793,declared_body_channels=sorted(allowed),minimum_native_actor_clearance_m=min(r['minimum_full_actor_clearance_m'] for r in rows),unchanged_native_floor_tolerance_m=.003,contacts_are_observations_only=True,contact_phase_count=len(observed),empty_preservation_only_names=sorted({r['name'] for r in empty_records}),split_release_native_frames=dict(left_required_through=42,left_release_interval=[42,48],right_required_through=48,world_transition=[48,60],full_world_release_from=60),corrections=dict(root_max_m=float(heights['root_z'].max()),cervical_each_max_deg=math.degrees(float(cervical['negative_x_each'].max())),released_mace_world_z_max_m=float(heights['mace_z'].max()),released_arm_global_curve=str(WORK/'floor_global_v2/PLAN.npz')),limitations=['Current body source fall and5.4s clock retained except nine declared action channels.','Native original model preservation and649pre-key actual surfaces do not certify visible contact quality.','New mace local cancellation keys require full saved half-frame replay.','Closed-volume containment is supported only where the actual original surfaces prove closed/oriented; any unsupported overlapping volumes remain explicit unresolved scope, not safety clearance.','No fresh death cloak/cache/render/game export/install/author acceptance.']))
    stage('diagnostic actor saved',candidate=str(candidate),sha256=sha(candidate))
except Exception as error:
    write(OUT/'FAILURE.json',dict(status='FAILED current diagnostic; no acceptance',type=type(error).__name__,error=str(error),complete_pre_key_phases=len(rows),source_sha256=SOURCE_SHA,source_inputs_preserved=True))
    raise
finally:
    for p,h in freeze['dependencies'].items():require(sha(p)==h,'Input changed during native actor job '+p)
