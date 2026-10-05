"""R84: exact accepted leftward R79 rear shot on the connected R80 gallop.

Preserve complete upper action and original fingers. No new rightward rear
turn, post-turn outward roll, detached shield correction or stretched grips.
"""
import sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import riding_shot_r80 as prior
approved=prior.approved;source=prior.source;c=prior.c;base=prior.base
OUT=HERE.parents[1]/'review/riding_rear_r84'
FPS=prior.FPS;COUNT=prior.COUNT;HORSE_SECONDS=prior.HORSE_SECONDS;SHOT_SECONDS=prior.SHOT_SECONDS
lower=prior.lower;apply=prior.apply;combine=prior.combine

def setup():
    s=source.setup();rows=json.loads((c.OUT/'fit_probe.json').read_text(encoding='utf-8'))
    frames=[]
    # Same assembly as the accepted native R79 renderer, including its rear
    # key poses. Straight R67 keys would change the approved rear arm action.
    for j in range(32):
        f,_=source.old.apply(s,j,rows)
        frames.append(approved.cache_source(s,source.correct(s,f)))
    s['rear_curve']=approved.PoseCurve(frames)
    s['shot_table']=list(range(1,approved.FRAME_COUNT+1))
    s['gait_basis']=[f['pose'].basis() for f in s['moving']]
    cal=s['left_cal'].copy();rest=base.br.Pose(s['stage'].sc.rig).fk({})
    cal['radial_lower']=rest.m['lowerarm_l'].to_3x3().inverted()@c.fit.physical_hand(rest).col[0]
    s['twist_cal']=cal
    return s

def upper(s,t):
    f=s['rear_curve'].frame(s,min(t,SHOT_SECONDS))
    # Native apply replaces the per-frame horse registry. Restore this source
    # frame before evaluating R79; the subsequent mounted apply installs its
    # own galloping frame. Neither evaluation can use the other's stale map.
    prior.r26.install_horse_samples(s['stage'],[f])
    result,checks=approved.apply(s,f,180)
    result['time_s']=t
    result['stationary_source_checks']=checks
    return result

def check(s,up,low,f,carry,bow,fitting):
    r=prior.check(s,up,low,f,carry,bow,fitting)
    old=up['stationary_source_checks']
    r['relative_aim_degrees']=180;r['torso_turn_deg']=old['torso_turn_deg']
    r['source_reach_error_m']=max(old['arm_target_error_m'].values())
    r['source_right_palm_error_m']=old['right_palm_error_m']
    r['source_turn_lower_error']=old['lower_body_error']
    if r['source_reach_error_m']>=.001:r['failures'].append('source_reach')
    if r['source_right_palm_error_m']>5e-6:r['failures'].append('source_right_palm')
    if r['source_turn_lower_error']>5e-6:r['failures'].append('source_lower_body')
    if not 0<=r['torso_turn_deg']<=120.00001:r['failures'].append('leftward_turn')
    if .82<=f['time_s']<=3.0 and fitting['contacts']['torso']:r['failures'].append('turn_shield_torso')
    return r
