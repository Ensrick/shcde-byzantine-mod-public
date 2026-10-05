"""R81 forward-right mounted shot; connected torso turn over accepted R80.

Reuse full coordinated action, native source horse and physical grips. No
post-turn arm refit, independent shield roll, finger edits or runtime changes.
"""
import sys, math
from pathlib import Path
import numpy as np
from mathutils import Vector, Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import riding_shot_r80 as prior
source=prior.source;c=prior.c;base=prior.base
OUT=HERE.parents[1]/'review/riding_diagonal_r81'
FPS=prior.FPS;COUNT=prior.COUNT
HORSE_SECONDS=prior.HORSE_SECONDS;SHOT_SECONDS=prior.SHOT_SECONDS
setup=prior.setup;lower=prior.lower;apply=prior.apply
AIM_DEGREES=-45

def upper(s,t):
    f=prior.upper(s,t);original=f['pose'];p=original.clone()
    yaw=AIM_DEGREES*prior.approved.torso_at(t)/120
    for n,weight in [('spine_01',.15),('spine_02',.45),('spine_03',.40)]:
        p.rotate(n,Quaternion(Vector((0,0,1)),math.radians(yaw*weight)))
    carry=p.m['spine_03']@original.m['spine_03'].inverted()
    result={**f,'pose':p,'bow_m':carry@f['bow_m'],'nock':carry@f['nock'],
        'arrow':carry@f['arrow'] if f['arrow'] is not None else None,
        'spear':carry@f['spear'],'aim_yaw_deg':yaw}
    # Complete arms remain rigid relative to the turned chest: this rejects
    # a detached palm, changed fingers or the old world-space roll shortcut.
    arm_names=set(original.subtree('upperarm_l')+original.subtree('upperarm_r'))
    result['arm_transport_error']=max(float(np.abs(np.array(p.m[n])-np.array(carry@original.m[n])).max()) for n in arm_names)
    result['turn_lower_error']=max(float(np.abs(np.array(p.m[n])-np.array(original.m[n])).max()) for n in p.order if n not in p.subtree('spine_01'))
    result['strap']=base.br.strap_path(p,s['stage'].kit['anchors'],result['spear'])
    return result

def combine(s,up,low):
    f,carry=prior.combine(s,up,low)
    for key in ('aim_yaw_deg','arm_transport_error','turn_lower_error'):f[key]=up[key]
    return f,carry

def check(s,up,low,f,carry,bow,fitting):
    result=prior.check(s,up,low,f,carry,bow,fitting)
    for key in ('aim_yaw_deg','arm_transport_error','turn_lower_error'):result[key]=f[key]
    for key in ('arm_transport_error','turn_lower_error'):
        if result[key]>5e-6:result['failures'].append(key)
    return result
