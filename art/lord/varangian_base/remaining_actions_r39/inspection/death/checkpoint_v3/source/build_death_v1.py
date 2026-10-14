"""Complete current-model death integration; root exclusive slot required.

Canonical preservation uses the original complete 188-action signature collector.
The accepted entire main-body fall is copied without rest/skeleton conversion.
Current original arms use the frozen 325-pose neutral-wrist adaptation and split
release. No source edit, geometry/material change, cape bake, render or install.
"""
from pathlib import Path
import bpy,sys,json,hashlib,math,gc
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

OWN=Path(__file__).resolve().parent
REPO=Path('${REPO_FWD}')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
SOURCE_SHA='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
PLAN=WORK/'complete_plan_v4/PLAN.npz'
SAMPLES=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz')
META=SAMPLES.with_suffix('.json')
OUT=Path(sys.argv[sys.argv.index('--')+1])
NATIVE=Path(sys.argv[sys.argv.index('--')+2])
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/skirt_restore_r29'),str(REPO/'art/lord/varangian_base/arm_reset_r26'),str(REPO/'art/lord/varangian_base/carry_skirt_r28'),str(OWN.parent),str(OWN.parent.parent/'existing_actions')]
import anim_cookbook as ac,gear_kit as gk,model_signature as ms
from guard import source_guard
from clavicle_guard import check_clavicles
from arm_model import ArmModel
from build_v3 import constraint_seal

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
matrix=lambda v:np.asarray(v,dtype=float)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def checkpoint(name,row):
    with (OUT/name).open('a',encoding='utf-8') as f:f.write(json.dumps(row,allow_nan=False)+'\n');f.flush()
def require(ok,message):
    if not ok:raise RuntimeError(message)
def stage(name,**kw):print('R39 DEATH STAGE',name,json.dumps(kw),flush=True)
def pose(rig):return {p.name:dict(mode=p.rotation_mode,location=list(p.location),scale=list(p.scale),q=list(p.rotation_quaternion),e=list(p.rotation_euler)) for p in rig.pose.bones}
def restore_pose(rig,values):
    for name,v in values.items():
        p=rig.pose.bones[name];require(p.rotation_mode==v['mode'],'Native mode drift '+name)
        p.location=v['location'];p.scale=v['scale']
        if p.rotation_mode=='QUATERNION':p.rotation_quaternion=v['q']
        else:p.rotation_euler=v['e']
def binding(ob):return dict(parent=ob.parent.name if ob.parent else None,parent_type=ob.parent_type,parent_bone=ob.parent_bone,inverse=matrix(ob.matrix_parent_inverse).tolist(),mode=ob.rotation_mode)
def stable_seals():
    return {o.name:dict(rest=ms.digest([(b.name,b.parent.name if b.parent else None,ms.matrix(b.matrix_local),b.inherit_scale,b.use_inherit_rotation,b.use_deform) for b in o.data.bones]),constraints=constraint_seal(o)) for o in bpy.data.objects if o.type=='ARMATURE'}

require(Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==SOURCE_SHA,'Exact approved current source required')
freeze=load(OWN/'DEATH_BUILD_V1_FREEZE.json')
for p,h in freeze['dependencies'].items():require(sha(p)==h,'Frozen input changed '+p)
OUT.mkdir(parents=True,exist_ok=False);NATIVE.mkdir(parents=True,exist_ok=False)
stage('input hashes verified')
z=np.load(SAMPLES,allow_pickle=False);plan=np.load(PLAN,allow_pickle=False)
require(len(z['phases'])==325 and np.array_equal(z['phases'],plan['source_phases']),'Complete source/plan required')
require(plan['controls'].shape==(325,12),'Incomplete current arm curve')
require(np.array_equal(plan['desired_mace_world'][60:],z['mace'][60:]),'Original released mace path changed')
with META.open(encoding='utf-8') as f:prefix=f.read(180000).split(',\n  "animated_objects":')[0]+'}'
meta=json.loads(prefix);bone_names=meta['bones']
require(len(bone_names)==83 and isinstance(bone_names[0],str),'Source bone schema changed')
scene=bpy.context.scene;scene.frame_set(240);bpy.context.view_layer.update()
body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];raw=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
reset=load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json');profile=json.loads(arms['R28_CLAVICLE_PROFILE'])
source_guard(arms,raw,reset);check_clavicles(arms,profile)
require(set(bone_names)==set(body.pose.bones.keys()),'Main-body names changed')
model=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),reset,load(REPO/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json'))
params=model.controls
require(np.max(abs(np.array([arms.pose.bones[n].rotation_euler[a] for n,a in params])-model.start))<1e-7,'Current original carry changed')
require(np.max(abs(z['world']-matrix(body.matrix_world)[None]))<1e-7,'Accepted source body world is not the current constant world')
for b in body.data.bones:
    expected=meta['rest'][b.name]
    require(np.max(abs(matrix(b.matrix_local)-expected['matrix']))<1e-7,'Body source rest mismatch '+b.name)
    require((b.parent.name if b.parent else None)==expected['parent'],'Body source parent mismatch '+b.name)
body_pose=pose(body);arm_pose=pose(arms);body_ad=body.animation_data;body_action_name=body_ad.action.name;body_slot_handle=body_ad.action_slot.handle
require(not arms.animation_data or not arms.animation_data.action,'Current arms already animated')
require(not mace.animation_data or not mace.animation_data.action,'Current mace already animated')
nla={o.name:[t.mute for t in o.animation_data.nla_tracks] if o.animation_data else [] for o in (body,arms,mace)}
mace_basis=matrix(mace.matrix_basis);mace_binding=binding(mace);seals=stable_seals()
mace_channels=dict(location=list(mace.location),scale=list(mace.scale),q=list(mace.rotation_quaternion),e=list(mace.rotation_euler))
def restore_mace():
    mace.location=mace_channels['location'];mace.scale=mace_channels['scale']
    if mace.rotation_mode=='QUATERNION':mace.rotation_quaternion=mace_channels['q']
    else:mace.rotation_euler=mace_channels['e']
fists={o.name:{p.name:matrix(p.matrix_basis) for p in o.pose.bones if any(s in p.name for s in ('thumb_','index_','middle_','ring_','pinky_'))} for o in (body,arms)}
require(all(len(v)==40 for v in fists.values()),'Original forty-finger samples missing')
stage('original full preservation signature begin')
protected=ms.signature();gc.collect()
stage('original full preservation signature complete',actions=len(protected['actions']))
for ob in (body,arms,mace):
    ad=ob.animation_data_create();ad.action=None
    for t in ad.nla_tracks:t.mute=True
visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground']
ground,_=gk.world_mesh(bpy.data.objects['Ground']);floor=float(ground[:,2].min())
require(np.ptp(ground[:,2])<1e-5,'Ground is not a horizontal floor authority')
floor_margin=.003
local_endpoints=load('D:/CodexArtWork/Lord_Remaining_Actions_R39/calm_walk/native_probe_v2/BASELINE.json')
butt=Vector(local_endpoints['actual_mace_local_butt']);head=Vector(local_endpoints['actual_mace_local_head'])
palm={s:Matrix(model.palms[s].tolist()) for s in ('l','r')}
original_right_mount=(arms.matrix_world@arms.pose.bones['hand_r'].matrix).inverted()@mace.matrix_world
original_grasp=matrix((arms.matrix_world@arms.pose.bones['hand_r'].matrix@palm['r']).inverted()@(arms.matrix_world@arms.pose.bones['hand_l'].matrix@palm['l']))
require(np.max(abs(original_grasp-plan['original_relative_grasp']))<2e-5,'True current grasp authority changed')
targets=['Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R14_Belt','Lord_R12_Articulated_Lamellar_Skirt','Male_Peasant_Legs','Lord_R17_Neck_and_Upper_Chest_Guard']
arm_parts=['Lord_R26_Rigid_Bracer_'+s for s in ('l','r')]+['Lord_R30_Scale_'+p+'_'+s for s in ('l','r') for p in ('upper','lower')]
contact_names=sorted(set(targets+arm_parts+['Lord_Mace']))
for n in contact_names:require(n in bpy.data.objects and not bpy.data.objects[n].hide_render,'Contact authority absent '+n)
def physical(index):
    surfaces={o.name:gk.world_mesh(o) for o in visible}
    below={n:dict(min_z=float(v[:,2].min()),below_floor_vertex_count=int(np.count_nonzero(v[:,2]<floor-floor_margin)),minimum_vertex=int(np.argmin(v[:,2]))) for n,(v,t) in surfaces.items()}
    bad={n:r for n,r in below.items() if r['below_floor_vertex_count']}
    # Counts/face identities are observations, never an automatic seam waiver.
    trees={n:BVHTree.FromPolygons(surfaces[n][0].tolist(),surfaces[n][1].tolist(),all_triangles=True) for n in contact_names}
    contacts={}
    for a in arm_parts+['Lord_Mace']:
        for b in targets:
            pairs=trees[a].overlap(trees[b])
            if pairs:contacts[a+'/'+b]=dict(pairs=len(pairs),arm_triangle_ids=sorted({int(i) for i,j in pairs}),body_triangle_ids=sorted({int(j) for i,j in pairs}))
    return below,bad,contacts
def apply(index):
    for j,name in enumerate(bone_names):
        body.pose.bones[name].matrix_basis=Matrix(z['basis'][index,j].tolist())
    # Exact original closed fists rather than historical float roundoff.
    for name,value in fists[body.name].items():body.pose.bones[name].matrix_basis=Matrix(value.tolist())
    for (name,axis),angle in zip(params,plan['controls'][index]):arms.pose.bones[name].rotation_euler[axis]=float(angle)
    restore_mace();bpy.context.view_layer.update()
    if z['phases'][index]>24:
        mace.matrix_world=Matrix(plan['desired_mace_world'][index].tolist());bpy.context.view_layer.update()
def native_check(index,previous=None):
    phase=float(z['phases'][index]);source_guard(arms,raw,reset);check_clavicles(arms,profile)
    require(stable_seals()==seals,'Original rest or constraints changed')
    require(binding(mace)==mace_binding,'Original weapon parent/inverse changed')
    for rig,values in ((body,fists[body.name]),(arms,fists[arms.name])):
        for name,value in values.items():require(np.max(abs(matrix(rig.pose.bones[name].matrix_basis)-value))<2e-6,'Original fist changed '+name)
    actual=np.array([matrix(body.pose.bones[n].matrix) for n in bone_names]);body_error=float(np.max(abs(actual-z['pose'][index])))
    require(body_error<2e-5,'Accepted full body not reproduced '+str((phase,body_error)))
    control_error=float(np.max(abs(np.array([arms.pose.bones[n].rotation_euler[a] for n,a in params])-plan['controls'][index])))
    require(control_error<2e-6,'Native control readback changed')
    actual_arm_world=matrix(arms.matrix_world);require(np.max(abs(actual_arm_world-z['chest'][index]@model.attachment))<2e-5,'Actual current torso/arm coupling changed')
    actual_mace=matrix(mace.matrix_world);mace_error=float(np.max(abs(actual_mace-plan['desired_mace_world'][index])))
    require(mace_error<2e-5,'Actual held/released weapon differs from declared path '+str((phase,mace_error)))
    r=arms.matrix_world@arms.pose.bones['hand_r'].matrix@palm['r'];l=arms.matrix_world@arms.pose.bones['hand_l'].matrix@palm['l']
    paired_error=float(np.max(abs(matrix(r.inverted()@l)-plan['original_relative_grasp'])))
    if phase<=21:require(paired_error<2e-5,'Required original both-hand grasp changed')
    right_mount_error=float(np.max(abs(matrix((arms.matrix_world@arms.pose.bones['hand_r'].matrix).inverted()@mace.matrix_world)-matrix(original_right_mount))))
    if phase<=24:require(right_mount_error<3e-6,'Required right hand mount changed')
    shaft=(mace.matrix_world@head-mace.matrix_world@butt).normalized();shaft_metrics={}
    for side,cup,held in (('l',l,phase<=21),('r',r,phase<=24)):
        delta=cup.translation-mace.matrix_world@butt;project=float(delta.dot(shaft));radial=float((delta-project*shaft).length)
        angle=math.degrees(cup.to_3x3().col[2].normalized().angle(shaft))
        shaft_metrics[side]=dict(required=held,shaft_projection_m=project,radial_mm=1000*radial,axis_angle_deg=angle)
    floor_observations,bad,contacts=physical(index)
    row=dict(source_phase=phase,accepted_body_max_matrix_error=body_error,native_control_error=control_error,actual_mace_max_matrix_error=mace_error,paired_matrix_error=paired_error,left_required=phase<=21,right_required=phase<=24,right_mount_error=right_mount_error,shaft=shaft_metrics,floor=floor_observations,below_floor=bad,contact_observations=contacts,contacts_not_automatically_accepted=True)
    return row

def key(storage,path,values,t):
    for i,v in enumerate(values):storage.setdefault((path,i),[]).extend([float(t),float(v)])
body_keys={};arm_keys={};mace_keys={};prev_quat={};pre=[]
try:
    stage('complete pre-key actual body and equipped surface tests begin',samples=325)
    for index,t in enumerate(z['phases']):
        scene.frame_set(int(t),subframe=float(t%1));apply(index);row=native_check(index);pre.append(row);checkpoint('PRE_KEY_PHASES.jsonl',row)
        require(not row['below_floor'],'Actual current equipment below floor '+str((float(t),row['below_floor'])))
        for name in bone_names:
            pb=body.pose.bones[name];path=f'pose.bones["{name}"]'
            key(body_keys,path+'.location',pb.location,t);key(body_keys,path+'.scale',pb.scale,t)
            if pb.rotation_mode=='QUATERNION':
                q=pb.rotation_quaternion.copy()
                if name in prev_quat:q.make_compatible(prev_quat[name])
                prev_quat[name]=q.copy();key(body_keys,path+'.rotation_quaternion',q,t)
            else:key(body_keys,path+'.rotation_euler',pb.rotation_euler,t)
        for (name,axis),angle in zip(params,plan['controls'][index]):arm_keys.setdefault((f'pose.bones["{name}"].rotation_euler',axis),[]).extend([float(t),float(angle)])
        key(mace_keys,'location',mace.location,t);key(mace_keys,'scale',mace.scale,t)
        if mace.rotation_mode=='QUATERNION':
            q=mace.rotation_quaternion.copy()
            if '_mace' in prev_quat:q.make_compatible(prev_quat['_mace'])
            prev_quat['_mace']=q.copy();key(mace_keys,'rotation_quaternion',q,t)
        else:key(mace_keys,'rotation_euler',mace.rotation_euler,t)
        if index%60==0:stage('pre-key phase complete',phase=float(t))
    # Separate contact review remains required; counts alone do not prove that
    # inner-arm contacts are hidden or only decorative overlapping seams.
    write(OUT/'PRE_KEY.json',dict(status='Full325 exact body/grip/source/fists/bounds/floor checked; contact pixels/classification pending',source_sha256=SOURCE_SHA,plan_sha256=sha(PLAN),phase_receipt=str(OUT/'PRE_KEY_PHASES.jsonl'),phase_receipt_sha256=sha(OUT/'PRE_KEY_PHASES.jsonl'),floor_tolerance_m=floor_margin,accepted_body_matrix_tolerance=2e-5))
    new=[]
    for name,owner,keys in [('Lord_R39_Melee_Death_Body',body,body_keys),('Lord_R39_Melee_Death_Arms',arms,arm_keys),('Lord_R39_Melee_Death_Mace',mace,mace_keys)]:
        action=ac.write_keys(name,owner,keys);action.use_fake_user=True;new.append(action.name)
    stage('full action replay before save')
    for i,t in enumerate(z['phases']):
        scene.frame_set(int(t),subframe=float(t%1));bpy.context.view_layer.update();row=native_check(i);checkpoint('KEYED_PHASES.jsonl',row)
        require(not row['below_floor'],'Assigned action current floor failure')
        require(row['contact_observations']==pre[i]['contact_observations'],'Assigned actual contacts differ')
    scene.frame_set(0);bpy.context.view_layer.update();scene.frame_start=0;scene.frame_end=162;scene.render.fps=30
    bpy.context.preferences.filepaths.save_version=0;candidate=NATIVE/'Lord_R39_Melee_Death.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);candidate_sha=sha(candidate)
    names=(body.name,arms.name,raw.name,mace.name);visible_names=[o.name for o in visible]
    stage('saved native reopen',sha256=candidate_sha)
    bpy.ops.wm.open_mainfile(filepath=str(candidate));scene=bpy.context.scene
    body,arms,raw,mace=[bpy.data.objects[n] for n in names]
    visible=[bpy.data.objects[n] for n in visible_names]
    for i,t in enumerate(z['phases']):
        scene.frame_set(int(t),subframe=float(t%1));bpy.context.view_layer.update();row=native_check(i);checkpoint('SAVED_PHASES.jsonl',row)
        require(not row['below_floor'],'Saved action current floor failure')
        require(row['contact_observations']==pre[i]['contact_observations'],'Saved actual contacts differ')
    scene.frame_set(162);bpy.context.view_layer.update()
    terminal=ms.digest({o.name:matrix(gk.world_mesh(o)[0]).tolist() for o in visible});terminal_body=ms.digest([(n,ms.matrix(body.pose.bones[n].matrix)) for n in bone_names]);terminal_mace=matrix(mace.matrix_world)
    held=[]
    for t in (163,192,282):
        scene.frame_set(t);bpy.context.view_layer.update()
        require(ms.digest({o.name:matrix(gk.world_mesh(o)[0]).tolist() for o in visible})==terminal,'Visible corpse not held '+str(t))
        require(ms.digest([(n,ms.matrix(body.pose.bones[n].matrix)) for n in bone_names])==terminal_body,'Full corpse body not held')
        require(np.array_equal(matrix(mace.matrix_world),terminal_mace),'Dropped weapon not held')
        held.append(t)
    # Read-only audit normalization reconstructs exact original source state,
    # never saves it, and retains all new actions solely for their digests.
    scene.frame_set(240);ac.play(body,bpy.data.actions[body_action_name])
    body.animation_data.action_slot=next(s for s in bpy.data.actions[body_action_name].slots if s.handle==body_slot_handle)
    for ob in (arms,mace):ob.animation_data.action=None
    restore_pose(body,body_pose);restore_pose(arms,arm_pose);restore_mace()
    for ob in (body,arms,mace):
        for track,mute in zip(ob.animation_data.nla_tracks,nla[ob.name]):track.mute=mute
    bpy.context.view_layer.update();source_guard(arms,raw,reset);check_clavicles(arms,profile)
    require(stable_seals()==seals,'Saved original constraint/rest drift')
    stage('canonical original full preservation signature begin')
    current=ms.signature()
    new_hashes={n:current['actions'].pop(n) for n in new}
    require(current==protected,'Protected canonical state changed '+str(ms.differences(protected,current)))
    write(OUT/'RESULTS.json',dict(status='PROPOSED COMPLETE BODY-ONLY DEATH; actual contact classification/multiview/cape/author approval pending',candidate=str(candidate),candidate_sha256=candidate_sha,source=str(SOURCE),source_sha256=SOURCE_SHA,source_approved_death=str(meta['source']),source_approved_death_sha256=meta['sha256'],plan=str(PLAN),plan_sha256=sha(PLAN),new_actions=new,new_action_hashes=new_hashes,frame_start=0,frame_end=162,fps=30,loop=False,source_samples=325,reopened_native_samples=325,original_complete188_action_and_model_signature_exact=True,held_final_checks=held,split_release=dict(left_required_through=21,left_release_interval=[21,24],right_required_through=24,weapon_transition=[24,30],exact_source_world_drop_from=30),original_mace_parent_inverse_retained=True,limitations=['Full original canonical recorded model/action fields, not all possible RNA.','Actual halfphase equipped-floor/source-body/guard tests; contacts require exact geometry and multiview classification before integration.','Calibrated cup/shaft metrics do not prove enclosed fingers or continuous between-sample collision.','No fresh cape, native2.1-second retime/export/install/game or author acceptance.']))
    stage('canonical death candidate complete',candidate=str(candidate),sha256=candidate_sha)
except Exception as error:
    write(OUT/'FAILURE.json',dict(status='FAIL',error=str(error),type=type(error).__name__,pre_key_samples=len(pre),new_actions=[a.name for a in bpy.data.actions if a.name.startswith('Lord_R39_Melee_Death')],source_sha256=SOURCE_SHA))
    raise
finally:
    for p,h in freeze['dependencies'].items():require(sha(p)==h,'Input changed during job '+p)
