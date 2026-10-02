import sys,json,math
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'hoplite_body_candidate')]
import common as c,carry,review as r
import bpy,numpy as np
r.HERE=HERE
contract=json.loads((HERE/'edit_contract.json').read_text());assert c.sha(c.CANDIDATE)==contract['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE))
ctx=carry.b1.Ctx();source,first,last=ctx.retarget('UAL1','Walk_Loop')
profile=[]
for i in range(32):
    carry.b1.ac.play(ctx.rig,source);t=first+(last-first)*i/32;ctx.scene.frame_set(math.floor(t),subframe=t%1)
    p=ctx.rig.pose.bones;profile.append(-(p['hand_r'].head-p['upperarm_r'].head).y)
profile=np.array(profile);profile-=profile.mean();profile/=np.max(np.abs(profile))
ref={'source':str(c.ART/'shared_humanoid/assets/UAL1_Standard.glb'),'sha256':c.sha(c.ART/'shared_humanoid/assets/UAL1_Standard.glb'),'author':'Quaternius','license':'CC0','clip':'Walk_Loop','use':'Original arm swing reference, retargeted only to measure a phase profile. Free-hand swing reduced to 20 mm; full-body baseline unchanged.','normalized_right_hand_forward_profile':profile.tolist()}
(HERE/'reference.json').write_text(json.dumps(ref,indent=2))
# Fresh reopen excludes the temporary reference rig/actions from the candidate.
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE))
original_actions=set(bpy.data.actions)
source_actions_digest=c.action_digest()
geometry={o.name:c.digest(c.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH'}
rig=bpy.data.objects[c.RIG];source_basis={pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones}
initial_frame=bpy.context.scene.frame_current
posing=r.unit.Posing();ctx=carry.b1.Ctx()
report={};channels={};new_actions=set()
for block in ['walk','run']:
    original=bpy.data.actions['Sentinel_'+block.capitalize()]
    action=original.copy();action.name='Sentinel_'+block.capitalize()+'_Carry_R1';action.use_fake_user=True
    new_actions.add(action)
    poses=[];rows=[];previous=None
    for i in range(32):
        carry.b1.ac.play(rig,original);bpy.context.scene.frame_set(i+1)
        old={pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones}
        ctx.finger_pose={n:rig.pose.bones[n].rotation_quaternion.copy() for n in carry.b1.FINGERS}
        profile_index=i if block=='walk' else (2*i)%32
        pose,rep=carry.correct(ctx,float(profile[profile_index])*.02,previous)
        previous=rep['left_grip']
        for n in old:
            if n not in carry.ARMS:assert max(abs(old[n][a][b]-rig.pose.bones[n].matrix_basis[a][b]) for a in range(4) for b in range(4))<2e-6,n
        poses.append({n:list(rig.pose.bones[n].rotation_quaternion) for n in carry.ARMS});rows.append(rep)
    poses.append(poses[0]);keys={}
    for n in carry.ARMS:
        for j in range(4):keys[(f'pose.bones["{n}"].rotation_quaternion',j)]=[v for i,p in enumerate(poses) for v in (i+1,p[n][j])]
    carry.b1.ac.replace_keys(action,keys)
    channels[block]={'action':action.name,'rotation_quaternion':{n:[p[n] for p in poses] for n in carry.ARMS}}
    report[block]={'samples':32,'left_wrist_bend_max_deg':max(row['left_grip']['wrist_bend_deg'] for row in rows),'grip_miss_max_mm':max(row['left_grip']['grip_miss_mm'] for row in rows),'right_arm_short_m_max':max(row['right_short_m'] for row in rows),'rows':rows}
    print('## corrected',block,'left wrist max',report[block]['left_wrist_bend_max_deg'],flush=True)
# Only the two new action datablocks cross into a fresh, undressed source scene.
# Render-time bow/helmet dressing cannot leak geometry, shaders or prop transforms.
library=HERE/'carry_actions.blend';bpy.data.libraries.write(str(library),new_actions,fake_user=True)
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE))
assert c.action_digest()==source_actions_digest
with bpy.data.libraries.load(str(library),link=False) as (src,dst):dst.actions=[d['action'] for d in channels.values()]
for a in dst.actions:a.use_fake_user=True
assert all(c.digest(c.mesh_state(bpy.data.objects[n]))==v for n,v in geometry.items())
candidate=HERE/'Sentinel_Carry_R1.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
manifest={'source':str(c.CANDIDATE),'source_sha256':c.sha(c.CANDIDATE),'candidate':str(candidate),'candidate_sha256':c.sha(candidate),'source_actions_sha256':source_actions_digest,'changes':'Only six arm quaternion channels in separate walk/run candidate actions. Source actions and all mesh data kept. Gear is dressed at review time.','actions':{b:d['action'] for b,d in channels.items()},'report':report,'reference':'reference.json','status':'pending author 3D review; no atlas or install'}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2));(HERE/'arms.json').write_text(json.dumps(channels,indent=2))
print('## saved',candidate,flush=True)
