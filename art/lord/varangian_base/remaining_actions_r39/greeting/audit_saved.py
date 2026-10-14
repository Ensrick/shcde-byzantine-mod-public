"""Saved complete greeting: original fists/limits, both arms, feet and native orders.

This samples actual saved poses, including half frames. Body surface tests are
triangle-overlap diagnostics, not continuous/coplanar/containment proof.
"""
from pathlib import Path
import bpy,json,sys,math,hashlib
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[4]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/arm_reset_r26'),str(REPO/'art/lord/varangian_base/carry_skirt_r28')]
import gear_kit as gk,anim_cookbook as ac
from guard import source_guard
from clavicle_guard import check_clavicles
OUT=Path(sys.argv[sys.argv.index('--')+1]);OUT.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
scene=bpy.context.scene;candidate=Path(bpy.data.filepath)
build=json.loads((candidate.parent/'BUILD.json').read_text(encoding='utf-8'))
assert sha(candidate)==build['candidate_sha256']
body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
rawarm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text())
profile=json.loads(rig['R28_CLAVICLE_PROFILE'])
assert body.animation_data.action.name==build['actions'][0] and rig.animation_data.action.name==build['actions'][1]
assert body.animation_data.action_slot and rig.animation_data.action_slot
scene.frame_set(0);bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get();deps.update()
evalrig=rig.evaluated_get(deps);right=evalrig.matrix_world@evalrig.pose.bones['hand_r'].matrix
original_mount=np.asarray(right.inverted()@mace.evaluated_get(deps).matrix_world)
digits={p.name:np.asarray(p.matrix_basis).copy() for p in body.pose.bones if any(w in p.name for w in ('thumb_','index_','middle_','ring_','pinky_'))}
left=[];heads=[];rows=[];prior={};first_pose=None;last_pose=None;foot_base=None
names=['Lord_R30_Scale_upper_l','Lord_R30_Scale_lower_l','Lord_R26_Rigid_Bracer_l','Lord_R30_Scale_upper_r','Lord_R30_Scale_lower_r','Lord_R26_Rigid_Bracer_r','Lord_Mace']
targets=['Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt','Male_Peasant_Legs']
for half in range(565):
    frame=half/2;scene.frame_set(math.floor(frame),subframe=frame%1);bpy.context.view_layer.update()
    source_guard(rig,rawarm,reset);check_clavicles(rig,profile)
    for n,value in digits.items():assert np.max(abs(np.asarray(body.pose.bones[n].matrix_basis)-value))<2e-6,('Original body fist changed',frame,n)
    deps=bpy.context.evaluated_depsgraph_get();deps.update();er=rig.evaluated_get(deps)
    hand=er.matrix_world@er.pose.bones['hand_r'].matrix
    mount_error=float(np.max(abs(np.asarray(hand.inverted()@mace.evaluated_get(deps).matrix_world)-original_mount)))
    assert mount_error<3e-6,('Original actual right-mace mount changed',frame,mount_error)
    feet={side:np.asarray(body.matrix_world@body.pose.bones['foot_'+side].head) for side in ('l','r')}
    if foot_base is None:foot_base={side:value.copy() for side,value in feet.items()}
    foot_error=max(float(np.linalg.norm(feet[side]-foot_base[side])) for side in feet)
    assert foot_error<3e-6,('Original standing feet moved',frame,foot_error)
    pose={}
    step=0.
    for actor in (body,rig):
        for p in actor.pose.bones:
            key=(actor.name,p.name);q=p.matrix_basis.to_quaternion()
            if key in prior:
                angle=q.rotation_difference(prior[key]).angle;angle=min(angle,2*math.pi-angle);step=max(step,math.degrees(angle))
            prior[key]=q.copy();pose[key]=np.asarray(p.matrix_basis).copy()
    assert step<3.,('Saved half-frame rotation jump',frame,step)
    if first_pose is None:first_pose=pose
    last_pose=pose
    contacts=None
    if half%12==0 or half==564:
        trees={}
        for name in set(names+targets):
            vertices,triangles=gk.world_mesh(bpy.data.objects[name]);assert len(vertices)>0 and len(triangles)>0
            trees[name]=BVHTree.FromPolygons(vertices.tolist(),triangles.tolist(),all_triangles=True)
        contacts={name+'/'+target:len(trees[name].overlap(trees[target])) for name in names for target in targets}
    rows.append(dict(frame=frame,right_mount_error=mount_error,foot_head_displacement_m=foot_error,
                     max_complete_pose_step_deg=step,physical_contact_pairs=contacts))
    left.append(list(er.matrix_world@er.pose.bones['hand_l'].head));heads.append(list(body.matrix_world@body.pose.bones['Head'].head))
    if half%120==0:print('R39 greeting saved half-frame audit',half,'/564',flush=True)
endpoint=max(float(np.max(abs(first_pose[name]-last_pose[name]))) for name in first_pose)
assert endpoint<3e-6,('Greeting first/final complete pose mismatch',endpoint)
timing=json.loads((OWN/'NATIVE_TIMING.json').read_text(encoding='utf-8'))
native={}
for key,table in timing['tables'].items():
    assert len(table['order'])==table['entries']
    native[key]=dict(entries=table['entries'],seconds=table['seconds_at_default_40Hz'],
                     source_frames=[6*(phase-1) for phase in table['order']],return_frame=0,
                     preview_rule='Display exactly3video frames at30fps per native phase entry; no interpolated claims of native smoothness')
result=dict(status='SAVED complete capeless greeting structural/mount/held-foot/loop audit; equipped pixel/cloth/author acceptance pending',
            candidate=str(candidate),candidate_sha256=sha(candidate),build_sha256=sha(candidate.parent/'BUILD.json'),
            samples=len(rows),source_fist_count=40,half_frame_interval=.5,actual_frame_range=[0,282],actual_fps=60,
            original_right_mace_mount_max_error=max(r['right_mount_error'] for r in rows),
            held_foot_head_max_displacement_m=max(r['foot_head_displacement_m'] for r in rows),
            max_complete_pose_half_step_deg=max(r['max_complete_pose_step_deg'] for r in rows),complete_endpoint_pose_max_error=endpoint,
            free_left_wrist_world_envelope_m=np.ptp(np.asarray(left),axis=0).tolist(),head_world_envelope_m=np.ptp(np.asarray(heads),axis=0).tolist(),
            source_contact_baseline=build['contact_baseline'],native_variants=native,checks=rows,
            limits=['Full565half-frame structural/neutral-wrist/fist/mount/foot-head/pose-step checks.',
                    'Actual equipped triangle tests48native-phase instants only, with source inherited-contact counts disclosed; not continuous/containment/coplanar clearance.',
                    'Bone foot-head checks are held-source support evidence, not an independently calibrated boot-sole plant check.',
                    'Raw protected meshes/materials/action preservation from builder still needs original-versus-saved independent audit.',
                    'Current action cape, complete native order production pixels, author verdict and game export remain open.'])
(OUT/'SAVED_AUDIT.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
print('R39 saved greeting audit complete',OUT/'SAVED_AUDIT.json',flush=True)
