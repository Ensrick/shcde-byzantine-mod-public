"""Reopened half-frame whole-chain, support, grip and seam checks."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
import numpy as np
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'finish_r1')]
from motion_common import Motion,b1,cc,ec
import finish_common
r=json.loads((HERE/'receipt.json').read_text());old=json.loads((HERE.parent/'r2/receipt.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
m=Motion();rows={};legs={n+'_'+s for s in 'lr' for n in ('thigh','calf','foot')}
fingers=[n for n in m.rig.pose.bones if n.name.startswith(('thumb_','index_','middle_','ring_','pinky_'))]
finish_common.pose(old,'rest',1);finger_basis={p.name:p.matrix_basis.copy() for p in fingers}
def md(a,b):return max(abs(x-y) for aa,bb in zip(a,b) for x,y in zip(aa,bb))
def angle(a,b):
    v=math.degrees(a.rotation_difference(b).angle);return min(v,360-v)
summary={'samples':0,'grip_mm':0.,'finger_matrix_delta':0.,'contact_count':0,'surface_samples':0,
    'maximum_half_frame_leg_deg':0.,'maximum_half_frame_arm_deg':0.,'nonleg_rotation_delta_deg':0.,
    'device_relative_pelvis_delta':0.,'device_relative_pelvis_translation_mm':0.,'device_relative_pelvis_rotation_deg':0.,
    'source_recovery_rotation_difference_deg':0.,'sole_min':1.,'endpoint_delta':0.,'plume_endpoint_delta_mm':0.,'maximum_planted_foot_xy_error_mm':0.}
for label in r['changed_actions']:
    spec=r['pairs'][label];count=spec['range'][1];records=[];previous=None
    finish_common.pose(r,label,1);opening={s:m.rig.matrix_world@m.rig.pose.bones['foot_'+s].head.copy() for s in 'lr'}
    finish_common.pose(r,label,count);closing={s:m.rig.matrix_world@m.rig.pose.bones['foot_'+s].head.copy() for s in 'lr'}
    reverse=label.endswith('_to_rest')
    for frame in [1+i*.5 for i in range(2*(count-1)+1)]:
        finish_common.pose(r,label,frame);now=b1.capture(m.rig)
        quat={n:m.rig.pose.bones[n].matrix.to_quaternion() for n in legs|{n+'_'+s for s in 'lr' for n in ('upperarm','lowerarm','hand')}}
        ankles={s:m.rig.matrix_world@m.rig.pose.bones['foot_'+s].head.copy() for s in 'lr'}
        relative=(m.rig.matrix_world@m.rig.pose.bones['pelvis'].matrix).inverted()@m.prop.matrix_world
        grip=cc.measurements(m.rig,m.prop);soles={s:b1.sole_min(m.ctx,s) for s in 'lr'}
        summary['grip_mm']=max(summary['grip_mm'],*(v['grip_error_mm'] for v in grip.values()))
        summary['finger_matrix_delta']=max(summary['finger_matrix_delta'],*(md(p.matrix_basis,finger_basis[p.name]) for p in fingers))
        summary['sole_min']=min(summary['sole_min'],*soles.values())
        contacts=ec.contacts(cc,m.prop) if frame.is_integer() and (int(frame)%4==1 or frame==count) else None
        if contacts is not None:
            summary['surface_samples']+=1;summary['contact_count']+=sum(contacts.values())
        if previous:
            summary['maximum_half_frame_leg_deg']=max(summary['maximum_half_frame_leg_deg'],*(angle(previous[n],quat[n]) for n in legs))
            summary['maximum_half_frame_arm_deg']=max(summary['maximum_half_frame_arm_deg'],*(angle(previous[n],quat[n]) for n in quat if n not in legs))
        previous=quat
        t=(frame-1)/(count-1);plant={}
        # Forward: L is planted through .50, R after .50. Reverse mirrors it.
        for s in 'lr':
            target=None
            if not reverse:
                if s=='l' and t<=.50:target=opening[s]
                if s=='r' and t>=.50:target=closing[s]
            else:
                if s=='r' and t<=.50:target=opening[s]
                if s=='l' and t>=.50:target=closing[s]
            if target is not None:
                error=(ankles[s]-target).xy.length*1000;plant[s]=error
                summary['maximum_planted_foot_xy_error_mm']=max(summary['maximum_planted_foot_xy_error_mm'],error)
        # Returns deliberately reverse the complete new entry. R2 independently
        # refit its low/high recovery arms, so its recovery is not that source.
        # Retain the difference for review, but test against the actual operation.
        if reverse:
            finish_common.pose(old,label,frame);source_recovery=b1.capture(m.rig)
            summary['source_recovery_rotation_difference_deg']=max(summary['source_recovery_rotation_difference_deg'],
                *(angle(now[n][0],source_recovery[n][0]) for n in now if n not in legs))
        reference_label='rest_to_'+label.replace('_to_rest','') if reverse else label
        reference_frame=count+1-frame if reverse else frame
        finish_common.pose(old,reference_label,reference_frame);original=b1.capture(m.rig)
        delta=max(angle(now[n][0],original[n][0]) for n in now if n not in legs)
        summary['nonleg_rotation_delta_deg']=max(summary['nonleg_rotation_delta_deg'],delta)
        oldrelative=(m.rig.matrix_world@m.rig.pose.bones['pelvis'].matrix).inverted()@m.prop.matrix_world
        summary['device_relative_pelvis_delta']=max(summary['device_relative_pelvis_delta'],md(relative,oldrelative))
        summary['device_relative_pelvis_translation_mm']=max(summary['device_relative_pelvis_translation_mm'],(relative.translation-oldrelative.translation).length*1000)
        summary['device_relative_pelvis_rotation_deg']=max(summary['device_relative_pelvis_rotation_deg'],angle(relative.to_quaternion(),oldrelative.to_quaternion()))
        records.append({'frame':frame,'feet':{s:list(ankles[s]) for s in 'lr'},'grips':grip,'sole':soles,'contacts':contacts,'planted_errors_mm':plant})
    summary['samples']+=len(records);rows[label]=records;print('CHECKED RIGHT-FIRST',label,len(records),flush=True)
seams=[];plume=bpy.data.objects['IB_Helmet10_plume']
def plume_co():
    ev=plume.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();arr=np.array([v.co[:] for v in mesh.vertices]);ev.to_mesh_clear();return arr
for label in r['changed_actions']:
    start,end=label.split('_to_');spec=r['pairs'][label]
    for frame,hold in ((1,start),(spec['range'][1],end)):
        finish_common.pose(r,label,frame);body=b1.capture(m.rig);prop=m.prop.matrix_world.copy();crest=plume_co()
        finish_common.pose(r,hold,1);other=b1.capture(m.rig)
        delta=max(max(angle(body[n][0],other[n][0]),(body[n][1]-other[n][1]).length) for n in body)
        plume_delta=float(np.linalg.norm((crest-plume_co())*70,axis=1).max()*1000)
        summary['endpoint_delta']=max(summary['endpoint_delta'],delta,md(prop,m.prop.matrix_world))
        summary['plume_endpoint_delta_mm']=max(summary['plume_endpoint_delta_mm'],plume_delta)
        seams.append({'action':label,'frame':frame,'hold':hold,'body_delta_deg_or_m':delta,'prop_delta':md(prop,m.prop.matrix_world),'plume_delta_mm':plume_delta})
order=[]
for label,records in rows.items():
    if not label.startswith('rest_to_'):continue
    a=Vector(records[0]['feet']['r']);mid=Vector(records[48]['feet']['r']);b=Vector(records[-1]['feet']['r'])
    la=Vector(records[0]['feet']['l']);lm=Vector(records[48]['feet']['l']);lb=Vector(records[-1]['feet']['l'])
    # Rig faces -Y. Back is +Y. At .6 seconds R has completed its step, L is unchanged.
    assert mid.y-a.y>.20 and (mid-b).length<.0005 and (lm-la).length<.0005 and lb.y-la.y<-.20
    order.append({'action':label,'right_back_by_midpoint_m':mid.y-a.y,'left_motion_by_midpoint_mm':(lm-la).length*1000,'left_forward_total_m':la.y-lb.y})
out={'candidate_sha256':r['candidate_sha256'],'source_sha256':r['source_sha256'],'summary':summary,'step_order':order,'seams':seams,'actions':rows,
    'limitations':['Half-frame rig/palm/socket/sole checks; real non-hand device/body BVH contacts every four integer frames.',
        'Forward upper-body rotations compare against R2 entry. Returns reverse the complete edited entry, so compare against the reversed R2 entry, with differences from old independently fitted recoveries retained separately.',
        'Relative device translation checked to 0.5 mm between integer fits, orientation to 0.05 degrees; component-wise mixed metre/rotation matrix delta remains reported, not used as an anatomical tolerance.',
        'Angles diagnose continuity, not universal human limits. Actual boot skin/weight transfer still require multi-angle visual review.',
        'The inherited aim left-sole penetration around 6.7 mm is not a complete floor-contact certificate.','No game test or deployment.']}
(HERE/'validation.json').write_text(json.dumps(out,indent=2)+'\n');print('RIGHT-FIRST CHECK SUMMARY',json.dumps(summary),flush=True)
assert summary['grip_mm']<.5 and summary['finger_matrix_delta']<1e-6 and summary['contact_count']==0
assert summary['maximum_planted_foot_xy_error_mm']<.5 and summary['nonleg_rotation_delta_deg']<.05
assert summary['device_relative_pelvis_translation_mm']<.5 and summary['device_relative_pelvis_rotation_deg']<.05
assert summary['endpoint_delta']<.25 and summary['plume_endpoint_delta_mm']<.02
