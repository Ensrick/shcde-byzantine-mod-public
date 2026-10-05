"""R85 rear-left riding shot; bounded trunk plus coordinated arm targets.

Preserve source fingers/native lengths. Never run world-space roll_outward
after torso yaw or counter-rotate the shield separately.
"""
import sys,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import riding_shot_r80 as prior
source=prior.source;c=prior.c;base=prior.base
OUT=HERE.parents[1]/'review/riding_rear_left_r85'
FPS=prior.FPS;COUNT=prior.COUNT;HORSE_SECONDS=prior.HORSE_SECONDS;SHOT_SECONDS=prior.SHOT_SECONDS
setup=prior.setup;lower=prior.lower;apply=prior.apply
AIM_DEGREES=135;TORSO_DEGREES=120

def upper(s,t):
    f=prior.upper(s,t);original=f['pose'];p=original.clone()
    w=prior.approved.torso_at(t)/120;torso=TORSO_DEGREES*w;extra=(AIM_DEGREES-TORSO_DEGREES)*w
    for n,weight in [('spine_01',.15),('spine_02',.45),('spine_03',.40)]:
        p.rotate(n,Quaternion(Vector((0,0,1)),math.radians(torso*weight)))
    carry=p.m['spine_03']@original.m['spine_03'].inverted()
    centre=(p.head('upperarm_l')+p.head('upperarm_r'))/2
    weapon=Matrix.Translation(centre)@Matrix.Rotation(math.radians(extra),4,'Z')@Matrix.Translation(-centre)@carry
    correction=Vector()
    # Solve one common reach correction for the two real wrists; do not move
    # hands separately and silently stretch the bow/string relationship.
    if abs(extra)>1e-7:
        for _ in range(12):
            changed=False
            for side in 'lr':
                delta=(weapon@original.m['hand_'+side]).translation+correction-p.head('upperarm_'+side)
                reach=p.length['upperarm_'+side]+p.length['lowerarm_'+side]-.004
                if delta.length>reach:correction-=delta.normalized()*(delta.length-reach);changed=True
            if not changed:break
    assert correction.length<=.06,'Rear-quarter paired grip exceeds permitted common reach adjustment'
    weapon=Matrix.Translation(correction)@weapon
    targets={side:weapon@original.m['hand_'+side] for side in 'lr'}
    if abs(extra)>1e-7:
        poles={side:weapon@original.head('lowerarm_'+side)-p.head('upperarm_'+side) for side in 'lr'}
        p=c.fit.fit_arm(p,targets['l'],poles['l'],s['left_cal'])
        p=source.old.fit_target(s,p,targets['r'],poles['r'])
        # Preserve a source-relative cylindrical grasp. The calibrated native
        # hinge is already fitted; axial roll is distinct from wrist orientation.
        before=c.measure(s,p,s['twist_cal'])
        baseline=c.measure(s,original,s['twist_cal'])['physical_wrist']['twist_deg']
        desired=baseline*(1-w)+30*w
        angle=before['physical_wrist']['twist_deg']-desired
        hand=p.m['hand_l'].copy();lo=p.m['lowerarm_l'].copy()
        axis=(p.head('hand_l')-p.head('lowerarm_l')).normalized()
        p.set('lowerarm_l',Matrix.Translation(lo.translation)@Quaternion(axis,math.radians(angle)).to_matrix().to_4x4()@lo.to_3x3().to_4x4())
        p.set('hand_l',hand)
    finger_names=[n for side in 'lr' for n in original.subtree('hand_'+side) if n!='hand_'+side]
    a=original.basis();b=p.basis()
    result={**f,'pose':p,'bow_m':weapon@f['bow_m'],'nock':weapon@f['nock'],
        'arrow':weapon@f['arrow'] if f['arrow'] is not None else None,'spear':carry@f['spear'],
        'aim_yaw_deg':AIM_DEGREES*w,'torso_yaw_deg':torso,'extra_aim_deg':extra,
        'common_reach_correction_m':correction.length,
        'hand_target_error':max(float(np.abs(np.array(p.m['hand_'+side])-np.array(targets[side])).max()) for side in 'lr'),
        'finger_local_error':max(float(np.abs(np.array(a[n])-np.array(b[n])).max()) for n in finger_names),
        'turn_lower_error':max(float(np.abs(np.array(p.m[n])-np.array(original.m[n])).max()) for n in p.order if n not in p.subtree('spine_01'))}
    result['strap']=base.br.strap_path(p,s['stage'].kit['anchors'],result['spear'])
    assert result['hand_target_error']<5e-6,'Unreachable paired bow/arrow grasp'
    return result

FIELDS=('aim_yaw_deg','torso_yaw_deg','extra_aim_deg','common_reach_correction_m','hand_target_error','finger_local_error','turn_lower_error')
def combine(s,up,low):
    f,carry=prior.combine(s,up,low)
    for k in FIELDS:f[k]=up[k]
    return f,carry

def check(s,up,low,f,carry,bow,fitting):
    result=prior.check(s,up,low,f,carry,bow,fitting)
    for k in FIELDS:result[k]=f[k]
    for k in ('hand_target_error','finger_local_error','turn_lower_error'):
        if result[k]>5e-6:result['failures'].append(k)
    if not 0<=result['torso_yaw_deg']<=120.00001:result['failures'].append('torso_turn')
    if .82<=f['time_s']<=3.0 and result['shield_contacts']['torso']:result['failures'].append('turn_shield_torso')
    return result
