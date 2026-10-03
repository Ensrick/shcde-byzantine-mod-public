"""R63: identify and correct the outside of the shooting forearm and shield.

Separate candidate. R62 and human-authored source model remain unchanged.
"""
import sys, json, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, Matrix, Quaternion
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_shoot_arm_r62 as r62
fit = r62.fit
old = fit.old
base = fit.base
OUT = base.ART / 'border_rider/review/shoot_outward_r63'

def shield_normal(s, p):
    # Native Sentinel shield is XY board with its painted face in +Z.
    return (p.m['lowerarm_l'] @ s['mount']).to_3x3().col[2].normalized()

def outer_direction(p):
    # Use actual left/right shoulders, not global X or the horse's heading.
    outward = p.head('upperarm_l') - p.head('upperarm_r')
    outward.z = 0
    return outward.normalized()

def short_delta(a,b):
    d = math.degrees(a.rotation_difference(b).angle)
    return min(d,360-d)

def physical(p, cal):
    fore=(p.head('hand_l')-p.head('lowerarm_l')).normalized()
    ph=fit.physical_hand(p)
    radial=ph.col[0]-fore*ph.col[0].dot(fore)
    reference=p.m['lowerarm_l'].to_3x3()@cal['radial_lower']
    reference-=fore*reference.dot(fore)
    assert min(reference.length,radial.length)>.05
    radial.normalize();reference.normalize()
    return dict(bend_deg=math.degrees(ph.col[1].angle(fore)),
        twist_deg=math.degrees(math.atan2(fore.dot(reference.cross(radial)),reference.dot(radial))))

def measure(s,p,cal):
    upper=(p.head('lowerarm_l')-p.head('upperarm_l')).normalized()
    fore=(p.head('hand_l')-p.head('lowerarm_l')).normalized()
    hinge=upper.cross(fore)
    assert hinge.length>.02
    hinge.normalize()
    expected=p.m['upperarm_l'].to_3x3()@cal['hinge_upper']
    # Recover flexion-only distal frame first, then isolate its axial roll.
    neutral=fit.axes(fore,hinge)@fit.axes(Vector((0,1,0)),cal['hinge_lower']).inverted()
    roll,swing=fit.audit.split((neutral.inverted()@p.m['lowerarm_l'].to_3x3()).to_quaternion(),Vector((0,1,0)))
    outside=outer_direction(p);target=outside-fore*outside.dot(fore)
    assert target.length>.20
    target.normalize();normal=shield_normal(s,p)
    return dict(physical_wrist=physical(p,cal),elbow_hinge_error_deg=math.degrees(expected.angle(hinge)),
        forearm_axial_roll_deg=roll,forearm_off_axis_swing_deg=swing,
        shield_outward_error_deg=math.degrees(normal.angle(target)),
        shield_face_normal=list(normal),anatomical_outward=list(outside),
        shoulder_relative_elbow_height_m=p.head('lowerarm_l').z-p.head('upperarm_l').z)

def roll_outward(s,p):
    fore=(p.head('hand_l')-p.head('lowerarm_l')).normalized()
    normal=shield_normal(s,p)
    normal-=fore*normal.dot(fore);normal.normalize()
    outside=outer_direction(p)
    target=outside-fore*outside.dot(fore)
    if target.length<.20:return None
    target.normalize()
    angle=math.atan2(fore.dot(normal.cross(target)),normal.dot(target))
    # Pronation is distinct from elbow flexion: rotate only around the actual
    # distal segment, keeping its head/tail and the supported hand target.
    hand=p.m['hand_l'].copy();m=p.m['lowerarm_l'].copy()
    q=Quaternion(fore,angle)
    p.set('lowerarm_l',Matrix.Translation(m.translation)@q.to_matrix().to_4x4()@m.to_3x3().to_4x4())
    p.set('hand_l',hand)
    return math.degrees(angle)

def candidates(s, f, cal, diagnostic=False):
    original=f['pose'];socket=s['rest']['pose'].m['hand_l'].inverted()@s['rest']['bow_m']
    neutral=base.br.Pose(s['stage'].sc.rig).fk({})
    chest=original.m['spine_03'].to_3x3()@neutral.m['spine_03'].to_3x3().inverted()
    guide=chest@Vector((.35,.15,-.65))
    choices=[];observations=[]
    for roll in range(-180,181,10):
        target=f['bow_m']@Matrix.Rotation(math.radians(roll),4,'Z')@socket.inverted()
        axis=(target.translation-original.head('upperarm_l')).normalized()
        for deg in range(-160,161,8):
            p=fit.fit_arm(original,target,Quaternion(axis,math.radians(deg))@guide,cal)
            lower_roll=roll_outward(s,p)
            if lower_roll is None:continue
            phy=physical(p,cal)
            shoulder=p.head('upperarm_l');elbow=p.head('lowerarm_l');wrist=p.head('hand_l')
            if diagnostic:observations.append(dict(pole_deg=deg,grip_roll_deg=roll,forearm_roll_deg=lower_roll,
                **phy,elbow_height=elbow.z-shoulder.z))
            if abs(lower_roll)>85:continue
            if phy['bend_deg']>30 or abs(phy['twist_deg'])>70:continue
            if elbow.z>shoulder.z+.07:continue
            arm_delta=sum(short_delta(p.m[n].to_quaternion(),original.m[n].to_quaternion())**2
                for n in ('upperarm_l','lowerarm_l','hand_l'))
            cost=phy['bend_deg']*.06+abs(phy['twist_deg'])*.10+abs(lower_roll)*.014+arm_delta*.0004
            choices.append(dict(cost=cost,pole_deg=deg,grip_roll_deg=roll,forearm_roll_deg=lower_roll,
                pose=p,physical_wrist_bend_deg=phy['bend_deg'],physical_wrist_twist_deg=phy['twist_deg']))
    if diagnostic:return observations
    if not choices:raise RuntimeError('No outward arm solution phase '+str(f['p']))
    bypole={}
    for c in choices:
        key=c['pole_deg']//8
        if key not in bypole or c['cost']<bypole[key]['cost']:bypole[key]=c
    return sorted(bypole.values(),key=lambda c:c['cost'])[:40]

def diagnose():
    s=old.setup();p0=base.br.Pose(s['stage'].sc.rig).fk({});cal=fit.audit.calibration(p0,'l')
    cal['radial_lower']=p0.m['lowerarm_l'].to_3x3().inverted()@fit.physical_hand(p0).col[0]
    rows=json.loads((fit.OUT/'fit_probe.json').read_text());result={}
    for i in (9,11,20,23):
        original=old.apply(s,i);f=r62.restore(s,original,rows[i]);data=candidates(s,f,cal,True)
        stages=[data]
        for pred in (lambda c:abs(c['forearm_roll_deg'])<=85,lambda c:c['bend_deg']<=30,
            lambda c:abs(c['twist_deg'])<=70,lambda c:c['elbow_height']<=.07):
            stages.append([c for c in stages[-1] if pred(c)])
        feasible=[c for c in data if c['bend_deg']<=30 and abs(c['twist_deg'])<=70 and c['elbow_height']<=.07]
        low_roll=sorted(feasible,key=lambda c:abs(c['forearm_roll_deg']))[:5]
        item=dict(filtered_counts=[len(x) for x in stages],least_roll_other_bounds=low_roll)
        result[str(i+1)]=item;print('## R63 diagnosis',i+1,json.dumps(item),flush=True)
    (OUT/'failed_fit_diagnosis.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

def choose_path(options):
    # Same source pose at both endpoints; guarantee identical branch and grip.
    start=options[0][0];options[0]=[start]
    options[-1]=[next(c for c in options[-1] if c['pole_deg']==start['pole_deg'] and c['grip_roll_deg']==start['grip_roll_deg'])]
    costs=[start['cost']];links=[]
    for i in range(1,len(options)):
        new=[];parents=[]
        for c in options[i]:
            values=[]
            for k,b in enumerate(options[i-1]):
                deltas=[short_delta(c['pose'].m[n].to_quaternion(),b['pose'].m[n].to_quaternion())
                    for n in ('upperarm_l','lowerarm_l','hand_l')]
                values.append(costs[k]+c['cost']+sum(v*v for v in deltas)*.015)
            k=min(range(len(values)),key=lambda k:values[k]);new.append(values[k]);parents.append(k)
        links.append(parents);costs=new
    index=min(range(len(costs)),key=lambda k:costs[k]);chosen=[options[-1][index]]
    for i in range(len(options)-2,-1,-1):
        index=links[i][index];chosen.append(options[i][index])
    return list(reversed(chosen))

def solve():
    OUT.mkdir(parents=True,exist_ok=True);s=old.setup()
    p0=base.br.Pose(s['stage'].sc.rig).fk({});cal=fit.audit.calibration(p0,'l')
    cal['radial_lower']=p0.m['lowerarm_l'].to_3x3().inverted()@fit.physical_hand(p0).col[0]
    rows=json.loads((fit.OUT/'fit_probe.json').read_text());frames=[];options=[];anchor_ids=[]
    for i,row in enumerate(rows):
        original=old.apply(s,i);f=r62.restore(s,original,row);frames.append(f)
        if i+1 in list(range(1,7))+list(range(16,25))+[32]:
            options.append(candidates(s,f,cal));anchor_ids.append(i)
            print('## R63 outward anchors',i+1,len(options[-1]),flush=True)
    path=choose_path(options);chosen=dict(zip(anchor_ids,path));result=[]
    socket=s['rest']['pose'].m['hand_l'].inverted()@s['rest']['bow_m']
    for i,f in enumerate(frames):
        if i in chosen:c=chosen[i];p=c['pose'];bow=f['bow_m'];arrow=f['arrow']
        else:
            a,b=(5,15) if i<15 else (23,31)
            w=old.prior.shot.ba.smooth((i-a)/(b-a));qa,qb=chosen[a],chosen[b]
            basis=f['pose'].basis()
            basis['upperarm_l']=qa['pose'].basis(['upperarm_l'])['upperarm_l'].to_quaternion().slerp(
                qb['pose'].basis(['upperarm_l'])['upperarm_l'].to_quaternion(),w).to_matrix().to_4x4()
            flex=[]
            for c0 in (qa,qb):
                local=c0['pose'].basis(['lowerarm_l'])['lowerarm_l'].to_3x3()
                flex.append((local@Matrix.Rotation(math.radians(-c0['forearm_roll_deg']),3,'Y')).to_quaternion())
            basis['lowerarm_l']=flex[0].slerp(flex[1],w).to_matrix().to_4x4()
            p=base.br.Pose(s['stage'].sc.rig).fk(basis)
            lower_roll=roll_outward(s,p)
            assert lower_roll is not None and abs(lower_roll)<=85.1,(i+1,lower_roll)
            # Interpolate wrist relationship in the supported forearm's own
            # frame, rather than imposing an independently rotated world hand.
            rel=[]
            for c0 in (qa,qb):
                rel.append((c0['pose'].m['lowerarm_l'].to_3x3().inverted()@c0['pose'].m['hand_l'].to_3x3()).to_quaternion())
            hand_rotation=p.m['lowerarm_l'].to_3x3()@rel[0].slerp(rel[1],w).to_matrix()
            p.set('hand_l',Matrix.Translation(p.head('hand_l'))@hand_rotation.to_4x4())
            roll=qa['grip_roll_deg']*(1-w)+qb['grip_roll_deg']*w
            bow=p.m['hand_l']@socket@Matrix.Rotation(math.radians(-roll),4,'Z')
            arrow=f['arrow']
            if arrow is not None:
                arrow=old.prior.shot.ba.br_frame(arrow.translation,(bow.translation-arrow.translation).normalized())
            phy=physical(p,cal)
            c=dict(pose=p,forearm_roll_deg=lower_roll,grip_roll_deg=roll,pole_deg=None,
                physical_wrist_bend_deg=phy['bend_deg'],physical_wrist_twist_deg=phy['twist_deg'],
                transition='Connected flexion-only arm interpolation, outward distal roll and forearm-relative wrist')
        p=c['pose'];data={k:v for k,v in c.items() if k not in ('pose','cost')}
        data.update(fit.audit.measure(p,cal,'l'))
        data.update(phase=f['p'],bow_matrix=list(map(list,bow)),
            arrow_matrix=list(map(list,arrow)) if arrow is not None else None,
            shield_face_normal=list(shield_normal(s,p)),anatomical_outward=list(outer_direction(p)))
        result.append(data)
        print('## R63 fit',f['p'],c['pole_deg'],c['grip_roll_deg'],round(c['forearm_roll_deg'],1),
            round(c['physical_wrist_bend_deg'],1),round(c['physical_wrist_twist_deg'],1),flush=True)
    (OUT/'fit_probe.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

def inspect():
    OUT.mkdir(parents=True, exist_ok=True)
    s = old.setup()
    p0 = base.br.Pose(s['stage'].sc.rig).fk({})
    cal = fit.audit.calibration(p0, 'l')
    cal['radial_lower'] = p0.m['lowerarm_l'].to_3x3().inverted() @ fit.physical_hand(p0).col[0]
    rest_hand=fit.physical_hand(p0)
    print('## R63 actual rest frame',dict(shield_normal_local=list(s['mount'].to_3x3().col[2].normalized()),
        radial_local=list(cal['radial_lower']),palm_normal_lower_local=list(p0.m['lowerarm_l'].to_3x3().inverted()@rest_hand.col[2]),
        hand_long_lower_local=list(p0.m['lowerarm_l'].to_3x3().inverted()@rest_hand.col[1])),flush=True)
    rows = json.loads((fit.OUT/'fit_probe.json').read_text())
    report = []
    for i, row in enumerate(rows):
        original = old.apply(s, i)
        f = r62.restore(s, original, row)
        p = f['pose']
        fore = (p.head('hand_l') - p.head('lowerarm_l')).normalized()
        n = shield_normal(s, p)
        outside = outer_direction(p)
        target = outside - fore * outside.dot(fore)
        if target.length < .05: raise RuntimeError('Outward projection degenerate')
        target.normalize()
        angle = math.atan2(fore.dot(n.cross(target)), n.dot(target))
        # Candidate diagnostic: keep actual elbow/wrist positions and bow grip,
        # roll the forearm, and separately measure resulting hand relationship.
        q = Quaternion(fore, angle)
        trial = p.clone()
        m = trial.m['lowerarm_l'].copy()
        trial.set('lowerarm_l', Matrix.Translation(m.translation) @ q.to_matrix().to_4x4() @ m.to_3x3().to_4x4())
        trial.set('hand_l', p.m['hand_l'])
        from verify_shoot_arm_r62 import physical
        phys = physical(trial, cal)
        report.append(dict(phase=i+1, normal=list(n), outside=list(outside),
            corrected_normal=list(shield_normal(s, trial)), fore=list(fore),
            desired_roll_deg=math.degrees(angle), wrist=phys,
            shoulder=list(p.head('upperarm_l')), elbow=list(p.head('lowerarm_l')), wrist_point=list(p.head('hand_l'))))
        if i in (0,8,11,20,23,27,31): print('## R63 inspect', report[-1], flush=True)
    (OUT/'inspection.json').write_text(json.dumps(report,indent=2), encoding='utf-8')

if __name__ == '__main__':
    if '--inspect' in sys.argv:inspect()
    elif '--diagnose' in sys.argv:diagnose()
    else:solve()
