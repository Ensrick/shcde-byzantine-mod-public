"""R80 forward riding shot: source clocks, connected seat, original grips.

Only a new offline candidate. Does not change R67/R79, sprite art or runtime.
"""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_forearm_r79 as approved
import shield_top_r74 as shield
source=approved.source;c=approved.c;base=approved.base
r28=c.old.prior.r28;r26=r28.r26
OUT=HERE.parents[1]/'review/riding_shot_r80'
FPS=30;COUNT=120;HORSE_SECONDS=.8;SHOT_SECONDS=3.6

def blend(a,b,u):
    ta,qa,sa=a.decompose();tb,qb,sb=b.decompose();qa.normalize();qb.normalize()
    if qa.dot(qb)<0:qb.negate()
    q=qa.slerp(qb,u);q.normalize()
    return Matrix.LocRotScale(ta.lerp(tb,u),q,sa.lerp(sb,u))

def setup():
    s=source.setup();rows=json.loads((c.OUT/'fit_probe.json').read_text())
    frames=[]
    for i in range(32):
        f,_=source.apply(s,i,rows);frames.append(f)
    s['shot_source']=frames
    s['shot_table']=json.loads((source.OUT/'review_receipt.json').read_text())['shot_table']
    s['shot_basis']=[f['pose'].basis() for f in frames]
    s['bow_sockets']=[f['pose'].m['hand_l'].inverted()@f['bow_m'] for f in frames]
    s['source_nocks']=[f['bow_m'].inverted()@f['nock'] for f in frames]
    s['curve']=approved.PoseCurve(frames)
    s['gait_basis']=[f['pose'].basis() for f in s['moving']]
    # Calibrate against the unmodified human rest rig, never a trial pose.
    cal=s['left_cal'].copy();rest=base.br.Pose(s['stage'].sc.rig).fk({})
    cal['radial_lower']=rest.m['lowerarm_l'].to_3x3().inverted()@c.fit.physical_hand(rest).col[0]
    s['twist_cal']=cal
    return s

def upper(s,t):
    # Reuse the complete continuous native curve machinery, applied to straight
    # R67 keys. Do NOT call the rear yaw cache or rear-aim transform here.
    # Action timing is now3.6s plus.4s recovery; source R67 remains unchanged.
    f=s['curve'].frame(s,min(t,3.6));f['time_s']=t
    if 9<=f['p']<=21:
        # A rotation spline can overshoot a string-reachable draw even when
        # every source key is valid. Keep the calibrated R67 bow-space draw
        # path, and refit the complete native right chain to its real palm.
        phase=f['p'];a=int(phase)-1;b=min(a+1,20);u=phase-int(phase)
        desired=f['bow_m']@s['source_nocks'][a].lerp(s['source_nocks'][b],u)
        p=f['pose'];socket=s['stage'].sc.grip['r']['socket'].translation
        target=p.m['hand_r'].copy();target.translation+=desired-p.m['hand_r']@socket
        p=source.old.fit_target(s,p,target,p.head('lowerarm_r')-p.head('upperarm_r'))
        f['pose']=p;f['nock']=p.m['hand_r']@socket
        f['arrow']=c.old.prior.shot.ba.br_frame(f['nock'],f['bow_m'].to_3x3()@Vector((0,1,0)))
    return f

def lower(s,t,offset=0):
    stage=s['stage'];position=((t+offset)%HORSE_SECONDS)*32/HORSE_SECONDS
    i=int(position)%32;j=(i+1)%32;u=position-int(position)
    a,b=s['moving'][i],s['moving'][j]
    horse_basis={n:blend(a['horse_basis'][n],b['horse_basis'][n],u) for n in a['horse_basis']}
    hp=r26.evaluate_horse(stage,horse_basis)
    basis={n:blend(s['gait_basis'][i][n],s['gait_basis'][j][n],u) for n in s['gait_basis'][i]}
    p=base.br.Pose(stage.sc.rig).fk(basis)
    bow=p.m['hand_l']@a['pose'].m['hand_l'].inverted()@a['bow_m']
    spear=p.m['spine_03']@a['pose'].m['spine_03'].inverted()@a['spear']
    f={**a,'pose':p,'horse_basis':horse_basis,'hp':hp,'frame':round(t+offset,8),'p':position,'action':'R80_Horse_Gallop','bow_m':bow,'spear':spear}
    return r28.synchronize_seat(stage,f)

def combine(s,up,low):
    basis=low['pose'].basis();ub=up['pose'].basis()
    for n in up['pose'].subtree('spine_01'):basis[n]=ub[n].copy()
    p=base.br.Pose(s['stage'].sc.rig).fk(basis)
    carry=p.m['spine_03']@up['pose'].m['spine_03'].inverted()
    f={**low,'pose':p,'p':up['p'],'time_s':up['time_s'],'bow_m':carry@up['bow_m'],'nock':carry@up['nock'],
       'arrow':carry@up['arrow'] if up['arrow'] is not None else None,'spear':carry@up['spear'],'reins':[]}
    f['strap']=base.br.strap_path(p,s['stage'].kit['anchors'],f['spear'])
    return f,carry

def apply(s,f):
    # Native sampled horse FK and connected rider are evaluated in this process.
    r26.install_horse_samples(s['stage'],[f]);c.fit.apply_frame(s,f);bow=s['flex'].apply(f)
    fitting=shield.apply(s,f,13,.010,-4,.004,.002)
    # Saddles/reins follow the current horse, never either shooting hand.
    c.old.prior.reins.apply(s['gear'],s['stage'],base,{**f,'pose':s['rest']['pose']})
    bpy.context.view_layer.update()
    return bow,fitting

def check(s,up,low,f,carry,bow,fitting):
    p=f['pose'];ids,pts=c.old.prior.source.source_hand_local(s['stage'])
    assert ids==s['reference']['ids']
    result=dict(time_s=f['time_s'],source_phase=f['p'],seat=r28.seat_check(s['stage'],f),bow=bow,
        original_fist_error_m=float(np.abs(pts-np.array(s['reference']['hand_local_coordinates'])).max()),
        lower_body_error=max(float(np.abs(np.array(p.m[n])-np.array(low['pose'].m[n])).max()) for n in p.order if n not in p.subtree('spine_01')),
        upper_transport_error=max(float(np.abs(np.array(p.m[n])-np.array(carry@up['pose'].m[n])).max()) for n in p.subtree('spine_01')),
        limb_length_error_m=max(abs((p.head(b)-p.head(a)).length-p.length[a]) for a,b in [('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l'),('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r')]),
        forearm=c.measure(s,p,s['twist_cal']),
        wrist_bend_deg={side:math.degrees((c.fit.physical_hand(p).col[1] if side=='l' else source.old.physical(p)).angle((p.head('hand_'+side)-p.head('lowerarm_'+side)).normalized())) for side in 'lr'},
        elbow_contacts=source.contacts(s,p),shield_contacts=fitting['contacts'])
    result['failures']=[]
    for name in ('original_fist_error_m','lower_body_error','upper_transport_error','limb_length_error_m'):
        if result[name]>5e-6:result['failures'].append(name)
    if abs(result['forearm']['forearm_axial_roll_deg'])>85:result['failures'].append('forearm_roll')
    if abs(result['forearm']['physical_wrist']['twist_deg'])>70:result['failures'].append('wrist_twist')
    if max(result['wrist_bend_deg'].values())>35:result['failures'].append('wrist_bend')
    if any(result['elbow_contacts'][side]['elbow_torso_pairs'] or result['elbow_contacts'][side]['elbow_capsule_clearance_m']<0 for side in 'lr'):result['failures'].append('elbow_body')
    if result['shield_contacts']['bow'] or result['shield_contacts']['string'] or result['shield_contacts']['horse']:result['failures'].append('shield_equipment')
    return result
