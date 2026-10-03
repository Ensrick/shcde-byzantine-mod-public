"""Fresh physical-frame sweep and adverse tests; no renders or source saves."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import render_shoot_arm_r62 as review
fit=review.fit;old=fit.old;base=fit.base;OUT=fit.OUT

def physical(p,cal):
    fore=(p.head('hand_l')-p.head('lowerarm_l')).normalized();ph=fit.physical_hand(p)
    ref=p.m['lowerarm_l'].to_3x3()@cal['radial_lower'];ref-=fore*ref.dot(fore)
    radial=ph.col[0]-fore*ph.col[0].dot(fore)
    assert min(ref.length,radial.length)>.05,'Degenerate physical wrist calibration'
    ref.normalize();radial.normalize()
    return dict(bend_deg=math.degrees(ph.col[1].angle(fore)),twist_deg=math.degrees(math.atan2(fore.dot(ref.cross(radial)),ref.dot(radial))))

def main():
    s=old.setup();rows=json.loads((OUT/'fit_probe.json').read_text());p0=base.br.Pose(s['stage'].sc.rig).fk({});cal=fit.audit.calibration(p0,'l')
    cal['radial_lower']=p0.m['lowerarm_l'].to_3x3().inverted()@fit.physical_hand(p0).col[0]
    frames=[];original=[]
    for i,row in enumerate(rows):
        f=old.apply(s,i);original.append(f['pose']);frames.append(review.restore(s,f,row))
    samples=[];previous=None
    for half in range(63):
        i=half//2;w=(half%2)*.5;a=frames[i];b=frames[min(i+1,31)]
        if w:
            basis=old.prior.r28.r26.rigid_blend_basis(a['pose'].basis(),b['pose'].basis(),w)
            p=base.br.Pose(s['stage'].sc.rig).fk(basis)
        else:p=a['pose']
        phy=physical(p,cal);anatomy=fit.audit.measure(p,cal,'l')
        assert phy['bend_deg']<30.1 and abs(phy['twist_deg'])<70.1,(half,phy)
        assert anatomy['hinge_plane_error_deg']<.06 and anatomy['lower_off_hinge_swing_deg']<.06
        gap=max((p.tail(up)-p.head(lo)).length for up,lo in [('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l')]);assert gap<3e-6
        base.bm.apply_rider(s['stage'].sc,p)
        ids,pts=old.prior.source.source_hand_local(s['stage']);fist=float(np.abs(pts-np.array(s['reference']['hand_local_coordinates'])).max());assert ids==s['reference']['ids'] and fist<3e-6
        # Quaternions q and -q describe the same orientation. Report the
        # shortest physical rotation, never interpret 348 degrees as a flip.
        step={}
        if previous:
            for n in ('upperarm_l','lowerarm_l','hand_l'):
                d=math.degrees(previous.m[n].to_quaternion().rotation_difference(p.m[n].to_quaternion()).angle);step[n]=min(d,360-d)
        samples.append(dict(phase=1+half*.5,physical_wrist=phy,anatomy=anatomy,connection_gap_m=gap,original_fist_error_m=fist,shortest_step_deg=step));previous=p
    fixture=frames[20]['pose'].clone();fore=(fixture.head('hand_l')-fixture.head('lowerarm_l')).normalized();fixture.rotate('hand_l',Quaternion(fore,math.pi))
    negative=physical(fixture,cal);assert abs(negative['twist_deg'])>110
    source_bad=fit.audit.measure(original[20],cal,'l');assert source_bad['hinge_plane_error_deg']>45
    report=dict(candidate_fit_sha256=base.sha(OUT/'fit_probe.json'),render_receipt_sha256=base.sha(OUT/'full_review_receipt.json'),script_sha256=base.sha(Path(__file__)),
        samples=samples,negative_controls=dict(wrist_half_turn=negative,rejected_source_hinge=source_bad),
        coverage='Fresh 32 keyed poses plus 31 half-phase FK interpolations: physical knuckle frame, actual rest hinge, connected lengths and nonempty original fist geometry. No files saved or rendering.',
        limitations=['This does not install native limit constraints or certify a clinical motion envelope.','Half-phase FK is a continuity diagnostic, not extra native sprite frames.','Cloth, equipment clearance, moving gait and author acceptance remain separate.'])
    (OUT/'physical_checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R62 fresh physical sweep passed',len(samples),'poses; old hinge and 180-degree wrist fixtures rejected',flush=True)
if __name__=='__main__':main()
