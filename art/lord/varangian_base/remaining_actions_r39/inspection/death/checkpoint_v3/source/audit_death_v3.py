"""Exact saved current death replay, all649 actual half frames and corpse hold.

Only root-exclusive headless native use. No scene save or source modification.
Canonical original188action/model collector remains unchanged.
"""
from pathlib import Path
import bpy,sys,json,hashlib,math,gc
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
OWN=Path(__file__).resolve().parent;REPO=Path('${REPO_FWD}')
ARGS=sys.argv[sys.argv.index('--')+1:];assert len(ARGS)==2
BUILD,OUT=map(Path,ARGS)
sys.path[:0]=[str(OWN),str(OWN.parent),str(OWN.parent.parent/'existing_actions'),str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/skirt_restore_r29'),str(REPO/'art/lord/varangian_base/arm_reset_r26'),str(REPO/'art/lord/varangian_base/carry_skirt_r28')]
import anim_cookbook as ac,gear_kit as gk,model_signature as ms
from guard import source_guard
from clavicle_guard import check_clavicles
from arm_model import ArmModel
from build_v3 import constraint_seal
from critical_surfaces_v3 import CriticalSurfaces, regression as critical_regression
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def array(v):return np.asarray(v,dtype=float)
def checkpoint(name,row):
    with (OUT/name).open('a',encoding='utf-8') as f:f.write(json.dumps(row,allow_nan=False)+'\n');f.flush()
def binding(ob):return dict(parent=ob.parent.name if ob.parent else None,parent_type=ob.parent_type,parent_bone=ob.parent_bone,inverse=array(ob.matrix_parent_inverse).tolist(),mode=ob.rotation_mode)
def stable_seals():return {o.name:dict(rest=ms.digest([(b.name,b.parent.name if b.parent else None,ms.matrix(b.matrix_local),b.inherit_scale,b.use_inherit_rotation,b.use_deform) for b in o.data.bones]),constraints=constraint_seal(o)) for o in bpy.data.objects if o.type=='ARMATURE'}
def restore_pose(rig,values):
    for n,v in values.items():
        p=rig.pose.bones[n];require(p.rotation_mode==v['mode'],'Original mode drift '+n);p.location=v['location'];p.scale=v['scale']
        if p.rotation_mode=='QUATERNION':p.rotation_quaternion=v['q']
        else:p.rotation_euler=v['e']

result=load(BUILD/'RESULT.json');require(Path(bpy.data.filepath).resolve()==Path(result['candidate']).resolve() and sha(result['candidate'])==result['candidate_sha256'],'Exact saved diagnostic actor required')
freeze=load(OWN/'DEATH_BUILD_V3_FREEZE.json')
for p,h in freeze['dependencies'].items():require(sha(p)==h,'Frozen death input changed '+p)
require(result['native_pre_key_frames']==649 and result['original_complete_canonical_signature_passed'],'Actual complete pre-key/preservation receipt absent')
require(sha(BUILD/'NATIVE_PRE_KEY.npz')==result['native_pre_key_packet_sha256'],'Actual pre-key packet changed')
require(sha(BUILD/'PRE_KEY_PHASES.jsonl')==result['pre_key_receipt_sha256'],'Actual pre-key receipt changed')
OUT.mkdir(parents=True,exist_ok=False)
packet=dict(np.load(BUILD/'NATIVE_PRE_KEY.npz',allow_pickle=False));original=load(BUILD/'ORIGINAL_POSE_AND_BINDINGS.json');protected=load(BUILD/'ORIGINAL_SIGNATURE.json')
scene=bpy.context.scene;require(scene.frame_start==0 and scene.frame_end==324 and scene.render.fps==60 and scene.render.fps_base==1,'Complete5.4s native clock changed')
body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];raw=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
reset=load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json');profile=json.loads(arms['R28_CLAVICLE_PROFILE']);model=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),reset,load(REPO/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json'))
source_guard(arms,raw,reset);check_clavicles(arms,profile)
bone_names=original['main_bone_names'];arm_bones=original['arm_bone_names'];require(len(bone_names)==83 and len(arm_bones)==73,'Complete saved rig coverage changed')
require(np.array_equal(packet['frames'],np.arange(0,324.01,.5)),'Complete saved half-phase proof plan absent')
for owner,name in ((body,result['new_actions'][1]),(arms,result['new_actions'][2]),(mace,result['new_actions'][3])):
    require(owner.animation_data.action and owner.animation_data.action.name==name and owner.animation_data.action_slot is not None,'Saved production action/slot absent '+owner.name)
visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground' and not any(m.type=='CLOTH' for m in o.modifiers)]
typed=load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json');roles={o['name']:o for o in typed['objects']}
write(OUT/'CRITICAL_NATIVE_REGRESSION.json',critical_regression())
critical_checker=CriticalSurfaces(bpy.data.objects['Lord_R30_Original_Closed_Hands'],typed['objects'])
ground,tri=gk.world_mesh(bpy.data.objects['Ground']);require(len(ground) and len(tri) and np.ptp(ground[:,2])<1e-5,'Actual saved Ground empty or changed');floor=float(ground[:,2].min());require(abs(floor+.004000000189989805)<1e-7,'Saved floor changed')
palms={s:Matrix(model.palms[s].tolist()) for s in ('l','r')}
contact_phases={0.,42.,48.,60.,90.,92.,106.,137.,149.,169.,170.,186.,208.,264.,324.}
body_targets=['Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R14_Belt','Lord_R12_Articulated_Lamellar_Skirt','Male_Peasant_Legs','Lord_R17_Neck_and_Upper_Chest_Guard']
parts=[o['name'] for o in typed['objects'] if o['role'] in ('arm_or_hand','head_or_helmet')]+['Lord_Mace']
contact_pairs=[(a,b) for a in parts for b in body_targets if a!=b]
pre_rows=[json.loads(line) for line in (BUILD/'PRE_KEY_PHASES.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()];require(len(pre_rows)==649,'Complete pre-key receipt missing')
rows=[];empty=[];contact_rows=[];maximum=0.
try:
    for index,t in enumerate(packet['frames']):
        t=float(t);scene.frame_set(int(t),subframe=float(t%1));bpy.context.view_layer.update()
        guard=source_guard(arms,raw,reset);check_clavicles(arms,profile)
        require(stable_seals()==original['stable_seals'],'Original saved skeleton or constraints changed')
        require(binding(mace)==original['mace_binding'],'Original mace parenting/inverse/mode changed')
        for rig in (body,arms):
            for n,v in original['original_fists'][rig.name].items():require(np.max(abs(array(rig.pose.bones[n].matrix_basis)-v))<2e-6,'Original saved closed fist changed '+n)
        body_error=float(np.max(abs(np.array([array(body.pose.bones[n].matrix) for n in bone_names])-packet['body_pose'][index])))
        arm_error=float(np.max(abs(np.array([array(arms.pose.bones[n].matrix) for n in arm_bones])-packet['arm_pose'][index])))
        arm_world_error=float(np.max(abs(array(arms.matrix_world)-packet['arm_world'][index])))
        mace_error=float(np.max(abs(array(mace.matrix_world)-packet['mace_world'][index])))
        actual_target_error=float(np.max(abs(array(mace.matrix_world)-packet['expected_mace_world'][index])))
        maximum=max(maximum,body_error,arm_error,arm_world_error,mace_error,actual_target_error)
        require(max(body_error,arm_error,arm_world_error,mace_error,actual_target_error)<2e-5,'Saved native body/arms/weapon differs from actual pre-key pose '+str((t,body_error,arm_error,arm_world_error,mace_error,actual_target_error)))
        right=arms.matrix_world@arms.pose.bones['hand_r'].matrix@palms['r'];left=arms.matrix_world@arms.pose.bones['hand_l'].matrix@palms['l']
        grasp=float(np.max(abs(array(right.inverted()@left)-original['original_grasp'])));mount=float(np.max(abs(array((arms.matrix_world@arms.pose.bones['hand_r'].matrix).inverted()@mace.matrix_world)-original['original_right_mount'])))
        if t<=42:require(grasp<2e-5,'Saved required paired grasp changed')
        if t<=48:require(mount<3e-6,'Saved required right-hand mount changed')
        surfaces={};floor_rows=[];bad=[];minimum=math.inf
        for o in visible:
            v,tr=gk.world_mesh(o)
            if not len(v) or not len(tr):
                require(not roles.get(o.name,{}).get('world_vertices',0),'Saved original nonempty component disappeared '+o.name);require(o.name in ('Male_Peasant_Feet','Varangian_Armour_Torso'),'Unexpected empty saved component '+o.name)
                empty.append(dict(native_frame=t,name=o.name,status='Empty original cutout retained; no physical pass'));continue
            require(np.isfinite(v).all(),'Nonfinite actual saved surface '+o.name);surfaces[o.name]=(v,tr);vertex=int(np.argmin(v[:,2]));minimum=min(minimum,float(v[vertex,2]));depth=max(0,floor-float(v[vertex,2]));count=int(np.count_nonzero(v[:,2]<floor-.003))
            r=dict(name=o.name,min_z=float(v[vertex,2]),minimum_vertex=vertex,minimum_world=v[vertex].tolist(),below_floor_mm=depth*1000,below_unchanged3mm_count=count);floor_rows.append(r)
            if count:bad.append(r)
        require('Lord_Mace' in surfaces and len(surfaces)>20,'Saved required physical actor role-set missing')
        critical=critical_checker.observe(surfaces,t);checkpoint('CRITICAL_PHASES.jsonl',critical)
        row=dict(native_frame=t,source_phase=t/2,body_matrix_error=body_error,arm_matrix_error=arm_error,arm_world_error=arm_world_error,mace_matrix_error=mace_error,actual_mace_target_error=actual_target_error,source_guard=guard,clavicle_guard=True,original_fists=True,paired_grasp_error=grasp,right_mount_error=mount,minimum_actual_clearance_m=minimum-floor,floor=floor_rows,floor_failures=bad)
        row['actual_all_phase_critical_surfaces']=critical
        checkpoint('SAVED_PHASES.jsonl',row);rows.append(row);require(not bad,'Saved actual floor failure '+str((t,bad)))
        require(not critical['critical_crossings'] and not critical['containment_failures'],'Saved actual hand/full mace through head/body '+str((t,critical['critical_crossings'],critical['containment_failures'])))
        # Same concrete vertex IDs/minima from the pre-key actual actor, within
        # native float readback precision; no numerical-only skin prediction.
        previous={r['name']:r for r in pre_rows[index]['floor']}
        for r in floor_rows:require(abs(r['min_z']-previous[r['name']]['min_z'])<2e-5,'Saved actual surface minimum changed '+str((t,r['name'])))
        if t in contact_phases:
            names={n for p in contact_pairs for n in p if n in surfaces};trees={n:BVHTree.FromPolygons(surfaces[n][0].tolist(),surfaces[n][1].tolist(),all_triangles=True) for n in names};contacts={}
            for a,b in contact_pairs:
                if a in trees and b in trees:
                    pairs=trees[a].overlap(trees[b])
                    if pairs:contacts[a+'/'+b]=dict(pair_count=len(pairs),first_pairs=[list(p) for p in pairs[:100]],part_triangle_ids=sorted({int(i) for i,j in pairs}),body_triangle_ids=sorted({int(j) for i,j in pairs}))
            cr=dict(native_frame=t,contacts=contacts,status='Actual saved surface contact observations, not visible/contact acceptance');contact_rows.append(cr);checkpoint('CONTACTS.jsonl',cr)
        if t%60==0:print('R39 DEATH SAVED V3 PHASE',t,minimum-floor,flush=True)
    scene.frame_set(324);bpy.context.view_layer.update();terminal_body=np.array([array(body.pose.bones[n].matrix) for n in bone_names]);terminal_arms=np.array([array(arms.pose.bones[n].matrix) for n in arm_bones]);terminal_mace=array(mace.matrix_world);terminal_surfaces={o.name:gk.world_mesh(o)[0] for o in visible};holds=[]
    for t in (325,354,444):
        scene.frame_set(t);bpy.context.view_layer.update()
        err=max(float(np.max(abs(np.array([array(body.pose.bones[n].matrix) for n in bone_names])-terminal_body))),float(np.max(abs(np.array([array(arms.pose.bones[n].matrix) for n in arm_bones])-terminal_arms))),float(np.max(abs(array(mace.matrix_world)-terminal_mace))))
        surface_error=0.
        for o in visible:
            v=gk.world_mesh(o)[0];require(v.shape==terminal_surfaces[o.name].shape,'Saved held surface count changed '+o.name)
            if len(v):surface_error=max(surface_error,float(np.max(abs(v-terminal_surfaces[o.name]))))
        require(err<2e-6 and surface_error<2e-6,'Saved terminal body/weapon/surfaces not held '+str((t,err,surface_error)));holds.append(dict(frame=t,max_matrix_error=err,max_surface_coordinate_drift_m=surface_error))
    write(OUT/'HOLDS.json',dict(status='PASS actual saved complete corpse holds',holds=holds))
    # Normalize only this read-only audit's memory to the original actor for the
    # unchanged full collector. Never save this normalization or skip original IDs.
    scene.frame_set(240)
    for o in (body,arms,mace):
        old=original['animation_data'][o.name];ad=o.animation_data_create();ad.action=bpy.data.actions[old['action']] if old['action'] else None
        if old['slot'] is not None:ad.action_slot=next(s for s in ad.action.slots if s.handle==old['slot'])
        for track,mute in zip(ad.nla_tracks,old['nla']):track.mute=mute
    for n,state in original['armature_states'].items():restore_pose(bpy.data.objects[n],state)
    mace.location=original['mace_channels']['location'];mace.scale=original['mace_channels']['scale'];mace.rotation_quaternion=original['mace_channels']['q'];bpy.context.view_layer.update()
    require(stable_seals()==original['stable_seals'],'Saved original stable seals changed')
    print('R39 DEATH SAVED V3 CANONICAL COMPLETE COLLECTOR',flush=True);actual=ms.signature();new_hashes={n:actual['actions'].pop(n) for n in result['new_actions']}
    # JSON persistence converts the collector's shape-key tuples to lists.
    # Its unchanged canonical encoding treats both identically; compare that
    # exact encoding, without omitting any protected ID/field or altering hashes.
    normalized_actual=json.loads(json.dumps(actual,sort_keys=True,default=str))
    require(ms.digest(actual)==ms.digest(protected),'Saved original188action/model canonical mismatch '+str(ms.differences(protected,normalized_actual)));require(new_hashes==result['action_hashes'],'Saved new action curves changed')
    write(OUT/'RESULT.json',dict(status=('UNACCEPTED actual saved649pose/model/clock/guards/grip/floor/corpse replay; overlapping critical volume containment unsupported' if any(r['actual_all_phase_critical_surfaces']['containment_unsupported'] for r in rows) else 'PASS actual saved649pose/model/clock/guards/grip/floor/supported critical surface/corpse replay; armor contact classification/cape/visual author approval pending'),candidate=result['candidate'],candidate_sha256=result['candidate_sha256'],native_clock=[0,324,60],duration_seconds=5.4,loop=False,saved_phase_count=len(rows),actual_saved_maximum_matrix_error=maximum,minimum_actual_saved_clearance_m=min(r['minimum_actual_clearance_m'] for r in rows),original_complete188action103mesh71material4rig_signature_exact=True,actual_all_phase_critical_surface_checks=649,critical_containment_unsupported_phase_count=sum(bool(r['actual_all_phase_critical_surfaces']['containment_unsupported']) for r in rows),critical_geometry_not_silently_treated_as_cleared=True,new_action_hashes=new_hashes,phase_receipt_sha256=sha(OUT/'SAVED_PHASES.jsonl'),holds_sha256=sha(OUT/'HOLDS.json'),actual_contact_phase_count=len(contact_rows),contacts_not_automatically_accepted=True,empty_original_cutouts=sorted({r['name'] for r in empty}),source_inputs_preserved=True,limitations=['Exact saved action verification does not establish visible cloth or contact quality.','Actual floor guard remains original3mm; stronger planning goal is disclosed by actual minima.','Actual open/nonmanifold/ambiguous volume containment remains explicitly unsupported, never an implicit critical safety pass.','No fresh cape, render, source overwrite, deployment or author approval.']))
except Exception as e:
    write(OUT/'FAILURE.json',dict(status='FAILED actual saved death replay',error=str(e),type=type(e).__name__,completed_phases=len(rows),candidate_sha256=result['candidate_sha256']));raise
finally:
    require(sha(result['candidate'])==result['candidate_sha256'],'Read-only native candidate changed')
    for p,h in freeze['dependencies'].items():require(sha(p)==h,'Frozen input changed during saved audit '+p)
