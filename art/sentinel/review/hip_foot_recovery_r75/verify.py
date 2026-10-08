"""R74 RED and R75 guard on actual world rotations, boot skin and source controls."""
import json,hashlib,math
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=Path('D:/CodexArtReviews/sentinel_hip_foot_recovery_r75')
OLD=Path('D:/CodexArtReviews/sentinel_planted_recovery_r74')
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def angle(a,b):
    return math.degrees(2*math.acos(min(1.,abs(float(np.dot(a,b)/np.linalg.norm(a)/np.linalg.norm(b))))))
def coordination(rows):
    start=rows[0]['rotations'];end=rows[-1]['rotations']
    span={n:angle(start[n],end[n]) for n in ('pelvis','foot_l')}
    assert all(v>30 for v in span.values()),'Empty/degenerate turn selection'
    progress=[{n:angle(start[n],r['rotations'][n])/span[n] for n in span} for r in rows]
    mismatch=max(abs(p['pelvis']-p['foot_l']) for p in progress)
    xy=np.array(rows[-1]['feet']['l'][:2])-rows[0]['feet']['l'][:2]
    assert np.linalg.norm(xy)>.01,'Empty left-foot adjustment'
    placement=[float(np.dot(np.array(r['feet']['l'][:2])-rows[0]['feet']['l'][:2],xy)/np.dot(xy,xy)) for r in rows]
    return {'rotation_spans_deg':span,'max_rotation_progress_mismatch':mismatch,
            'max_left_placement_hip_turn_progress_mismatch':max(abs(q-p['pelvis']) for q,p in zip(placement,progress)),
            'records':[{'phase':r['phase'],'pelvis':p['pelvis'],'left_foot':p['foot_l'],'left_placement':q} for r,p,q in zip(rows,progress,placement)]}
def main():
    red=coordination(read(ROOT/'baseline_probe/actual_boot_contacts.json')['records'])
    assert red['max_rotation_progress_mismatch']>.8,'Known rejected R74 did not reproduce'
    boots=read(ROOT/'boot_audit/actual_boot_contacts.json')['records'];green=coordination(boots)
    assert green['max_rotation_progress_mismatch']<.001,green
    assert green['max_left_placement_hip_turn_progress_mismatch']<.001,green
    assert all(min(r['sole_vertices'].values())>20 for r in boots)
    minimum=min(r['sole_min_z_m'][s] for r in boots for s in 'lr')
    assert minimum>=-.0001
    assert all(min(r['sole_min_z_m'].values())<.001 for r in boots)
    start=boots[0]['feet'];end=boots[-1]['feet']
    land=next(r['phase'] for r in boots if np.linalg.norm(np.array(r['feet']['r'])-end['r'])<.001)
    drift=max(np.linalg.norm(np.array(r['feet']['l'])-start['l']) for r in boots if r['phase']<land)
    assert drift<.003
    rise=max(r['feet']['r'][2]-start['r'][2] for r in boots);assert rise>=.07
    equipped=read(ROOT/'audit/release_level_contact.json')
    assert len(equipped['records'])==69
    assert not any(r['arm_surface_pairs'] or r['contained_arm_points'] for r in equipped['records'])
    a=read(OLD/'final/pattern_1/release_level_motion.json')['samples']
    b=read(ROOT/'final/pattern_1/release_level_motion.json')['samples']
    allowed={'pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r'}
    error=max(float(np.abs(np.array(x['basis'][n])-np.array(y['basis'][n])).max()) for x,y in zip(a,b) for n in x['basis'] if n not in allowed)
    assert error<2e-5,('unrequested local control change',error)
    assert all(r['frame']['arrow'] is None for r in b[45:])
    protected=read(HERE/'incident.json')['protected_r74']
    assert all(sha(HERE.parent/'planted_recovery_r74'/n)==h for n,h in protected.items())
    receipt=read(ROOT/'preview_receipt.json')
    assert receipt['native_arrow_release_update']==45 and receipt['native_shot_s']==3.225
    assert next(r for r in receipt['outputs'] if r['file']=='shot_complete_40fps.gif')['duration_ms']==3950
    report={'baseline_red':red,'candidate':green,'checks':{'sampled_boot_poses':len(boots),'minimum_boot_sole_z_m':minimum,'one_foot_supported_each_sample':True,'right_landing_phase':land,'left_drift_before_landing_m':drift,'right_lift_m':rise,'equipped_arm_body_poses':69,'crossings':0,'protected_upper_local_control_error':error,'r74_source_files_unchanged':True,'native_arrow_event':45,'installed':False},'limits':'Action-specific sampled coordination/contact guard; not continuous collision, dynamic balance or author naturalness certification. Self-audit by Sol; author verdict pending.'}
    (ROOT/'regression.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('baseline_red','candidate')}))
    print('R74 RED mismatch',red['max_rotation_progress_mismatch'],'R75 mismatch',green['max_rotation_progress_mismatch'])
if __name__=='__main__':main()
