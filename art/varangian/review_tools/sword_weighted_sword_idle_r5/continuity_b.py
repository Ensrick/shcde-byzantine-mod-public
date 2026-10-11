"""Reopen actual saved poses, distinguish signed quaternion jump from rotation arc."""
import bpy, math, json, hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4]; H=Path(__file__).resolve().parent
O=R/'art/varangian/review/sword_weighted_sword_idle_r5'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
m=json.loads((O/'manifest_a.json').read_text()); assert m['failures']==['Half-frame discontinuity above6deg']
C=O/m['candidate'];assert sha(C)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rows=[];old=None;last_hand=None
def angle(q,p):return math.degrees(2*math.acos(min(1.,max(0.,abs(q.dot(p))))))
for i in range(169):
    f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    qs={b.name:b.matrix.to_quaternion().normalized() for b in rig.pose.bones}
    if old:
        raw={n:math.degrees(old[n].rotation_difference(q).angle) for n,q in qs.items()}
        principal={n:angle(old[n],q) for n,q in qs.items()}
        matrix={n:math.degrees(math.acos(max(-1.,min(1.,(((old[n].to_matrix().transposed()@q.to_matrix())[0][0]+(old[n].to_matrix().transposed()@q.to_matrix())[1][1]+(old[n].to_matrix().transposed()@q.to_matrix())[2][2])-1)/2)))) for n,q in qs.items()}
        assert max(abs(principal[n]-matrix[n]) for n in qs)<.2
    else:raw=principal={n:0 for n in qs}
    hand=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation.copy()
    rows.append({'frame':f,'max_raw_signed_angle_deg':max(raw.values()),'max_adjacent_world_bone_step_deg':max(principal.values()),'signed_flip_bones':{n:{'dot':old[n].dot(q),'raw_angle':raw[n],'principal_angle':principal[n]} for n,q in qs.items() if old and raw[n]>6},'right_hand_step_m':(hand-last_hand).length if last_hand else 0})
    old={n:q.copy() for n,q in qs.items()};last_hand=hand
assert any(x['signed_flip_bones'] for x in rows),'No actual saved source witness of the red check'
assert max(x['max_adjacent_world_bone_step_deg'] for x in rows)<6,'Genuine native rotation discontinuity remains'
r={'state':'SAVED_POSE_QUATERNION_SIGN_SEMANTIC_DIAGNOSIS_CONFIRMED','candidate_sha256':sha(C),'native_saved_poses':169,'old_red_max_degrees':max(x['max_raw_signed_angle_deg'] for x in rows),'principal_max_degrees':max(x['max_adjacent_world_bone_step_deg'] for x in rows),'max_right_hand_step_m':max(x['right_hand_step_m'] for x in rows),'method':'Original signed rotation_difference angle reproduced on saved native matrices. Quaternion abs dot gives shortest rotation arc; independently compared to principal matrix trace angle. A quaternion and its negation represent the identical orientation.','rows':rows,'limits':'Scoped sampled continuity; no new contact or geometry claim. Complete original169 saved contact/preservation rows remain frozen in manifest_a.json, unchanged candidate hash.'}
(O/'continuity_b.json').write_text(json.dumps(r,indent=2)+'\n');print('NATIVE_CONTINUITY_WITNESS',r['old_red_max_degrees'],r['principal_max_degrees'],flush=True)
assert sha(C)==m['candidate_sha256']
