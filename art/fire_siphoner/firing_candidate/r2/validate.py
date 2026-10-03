"""Reopen candidate, measure full actions including half frames and original joins."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'finish_r1')]
from motion_common import Motion,b1,cc,ec
import finish_common
r=json.loads((HERE/'receipt.json').read_text());old=json.loads((UNIT/'finish_r1/final_receipt.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
m=Motion();rows={};joints={n+'_'+s for s in 'lr' for n in ('thigh','calf','foot')}
changed=[k for k,v in r['pairs'].items() if v['body']!=old['pairs'][k]['body']]
finger_names=[n for n in m.rig.pose.bones.keys() if n.startswith(('thumb_','index_','middle_','ring_','pinky_'))]
finish_common.pose(old,'rest',1);fingers={n:m.rig.pose.bones[n].matrix_basis.copy() for n in finger_names}
def md(a,b):return max(abs(x-y) for ra,rb in zip(a,b) for x,y in zip(ra,rb))
def angle(a,b):
    v=math.degrees(a.rotation_difference(b).angle);return min(v,360-v)
summary={'grip_mm':0.,'nonleg_pose_delta':0.,'finger_matrix_delta':0.,'sole_min':1.,'sole_max':-1.,'source_sole_min':1.,'source_sole_max':-1.,'sole_change_mm':0.,'planted_ankle_delta_mm':0.,'contact_count':0,'samples':0,'endpoint_delta':0.,'maximum_half_frame_leg_deg':0.,'maximum_half_frame_arm_deg':0.}
for label in changed:
    spec=r['pairs'][label];count=spec['range'][1];samples=[1+i*.5 for i in range(2*(count-1)+1)];previous=None;records=[]
    for frame in samples:
        finish_common.pose(r,label,frame);now=b1.capture(m.rig)
        quat={n:m.rig.pose.bones[n].matrix.to_quaternion() for n in joints|{n+'_'+s for s in 'lr' for n in ('upperarm','lowerarm','hand')}}
        ankles={s:m.rig.matrix_world@m.rig.pose.bones['foot_'+s].head.copy() for s in 'lr'}
        grips=cc.measurements(m.rig,m.prop);soles={s:b1.sole_min(m.ctx,s) for s in 'lr'}
        fdelta=max(md(m.rig.pose.bones[n].matrix_basis,fingers[n]) for n in finger_names)
        summary['finger_matrix_delta']=max(summary['finger_matrix_delta'],fdelta)
        summary['grip_mm']=max(summary['grip_mm'],*(v['grip_error_mm'] for v in grips.values()))
        summary['sole_min']=min(summary['sole_min'],*soles.values());summary['sole_max']=max(summary['sole_max'],*soles.values())
        contacts=ec.contacts(cc,m.prop) if frame.is_integer() and (int(frame)%4==1 or frame==count) else None
        if contacts:summary['contact_count']+=sum(contacts.values())
        deltas={n:angle(previous[n],quat[n]) for n in quat} if previous else {}
        if deltas:
            summary['maximum_half_frame_leg_deg']=max(summary['maximum_half_frame_leg_deg'],*(deltas[n] for n in joints))
            summary['maximum_half_frame_arm_deg']=max(summary['maximum_half_frame_arm_deg'],*(deltas[n] for n in deltas if n not in joints))
        previous=quat;comparison=None
        if label in ('rest_to_ready','ready_to_rest','rest_to_aim','aim_to_rest','ready_to_aim','aim_to_ready'):
            finish_common.pose(old,label,frame);original=b1.capture(m.rig)
            oldsoles={s:b1.sole_min(m.ctx,s) for s in 'lr'}
            summary['source_sole_min']=min(summary['source_sole_min'],*oldsoles.values());summary['source_sole_max']=max(summary['source_sole_max'],*oldsoles.values())
            summary['sole_change_mm']=max(summary['sole_change_mm'],*(abs(oldsoles[s]-soles[s])*1000 for s in 'lr'))
            comparison={'nonleg':max(max(angle(now[n][0],original[n][0]),(now[n][1]-original[n][1]).length) for n in now if n not in joints),
                        'ankles_mm':{s:(m.rig.matrix_world@m.rig.pose.bones['foot_'+s].head-ankles[s]).length*1000 for s in 'lr'}}
            summary['nonleg_pose_delta']=max(summary['nonleg_pose_delta'],comparison['nonleg'])
            summary['planted_ankle_delta_mm']=max(summary['planted_ankle_delta_mm'],*comparison['ankles_mm'].values())
        records.append({'frame':frame,'grips':grips,'sole':soles,'contacts':contacts,'half_frame_angles':deltas,'original_comparison':comparison})
    rows[label]=records;summary['samples']+=len(records);print('CHECKED',label,len(records),flush=True)
# Compare complete action endpoints with the corresponding saved hold.
seams=[]
for label in changed:
    if '_to_' not in label:continue
    start,end=label.split('_to_');spec=r['pairs'][label]
    for frame,hold in ((1,start),(spec['range'][1],end)):
        finish_common.pose(r,label,frame);body=b1.capture(m.rig);prop=m.prop.matrix_world.copy()
        finish_common.pose(r,hold,1);other=b1.capture(m.rig)
        delta=max(max(angle(body[n][0],other[n][0]),(body[n][1]-other[n][1]).length) for n in body)
        pdelta=md(prop,m.prop.matrix_world);seams.append({'action':label,'frame':frame,'hold':hold,'body_delta_deg_or_m':delta,'prop_matrix_delta':pdelta})
        summary['endpoint_delta']=max(summary['endpoint_delta'],delta,pdelta)
out={'candidate_sha256':r['candidate_sha256'],'source_sha256':r['source_sha256'],'summary':summary,'seams':seams,'actions':rows,
     'limitations':['Physical prop versus torso and non-hand forearm contact sampled every four integer frames; palm sockets and limb motion sampled every half frame.',
                   'Original animated plume track retained because head and torso poses/time are unchanged; fresh cloth simulation not run.',
                   'Bone angle diagnostics are continuity measures, not universal human limits. Actual knee/foot skin still requires multi-angle pixel review.',
                   'Old complete actions remain unchanged, including their remaining small floating-foot or device-contact defects.']}
(HERE/'validation.json').write_text(json.dumps(out,indent=2)+'\n');print('REOPENED CHECK SUMMARY',json.dumps(summary),flush=True)
# Half-frame quaternion interpolation adds sub-millimetre error between exact
# integer fits; keep the actual reported values, with a 0.5-mm review boundary.
assert summary['grip_mm']<.5 and summary['finger_matrix_delta']<1e-6
assert summary['nonleg_pose_delta']<.05 and summary['planted_ankle_delta_mm']<.5
assert summary['endpoint_delta']<.25,('end seam',seams)
assert summary['contact_count']==0,('new contact',summary)
