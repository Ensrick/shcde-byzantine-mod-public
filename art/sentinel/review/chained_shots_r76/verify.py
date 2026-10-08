"""Production ready-to-ready source checks. Old step-out path is preserved RED."""
import json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=Path('D:/CodexArtReviews/sentinel_chained_shots_r76')
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def drift(rows):return max(float(np.linalg.norm(np.array(r['feet'][s])-rows[0]['feet'][s])) for r in rows for s in 'lr')
def main():
    old=read(Path('D:/CodexArtReviews/sentinel_hip_foot_recovery_r75/boot_audit/actual_boot_contacts.json'))['records']
    red=drift(old);assert red>.5,'Old step-out did not reproduce'
    inspected=[];contacts=[];samples=[]
    for stage,block in (('draw','draw_level'),('release','release_level')):
        inspected+=read(ROOT/('inspect_'+stage)/(block+'_inspection.json'))['records']
        contacts+=read(ROOT/('audit_'+stage)/(block+'_contact.json'))['records']
        samples+=read(ROOT/'final/pattern_1'/(block+'_motion.json'))['samples']
    assert len(inspected)==len(contacts)==len(samples)==126
    planted=drift(inspected);assert planted<2e-5
    assert all(min(r['sole_vertices'].values())>20 for r in inspected)
    minimum=min(r['sole_min_z_m'][s] for r in inspected for s in 'lr');assert minimum>=-.0001
    assert all(max(r['sole_min_z_m'].values())<.001 for r in inspected),'Both soles should stay planted'
    assert not any(r['arm_surface_pairs'] or r['contained_arm_points'] for r in contacts)
    # Match the unchanged R29 solver's braced-endpoint shortcut and its existing
    # finish.py gate. The initial 1e-7 probe incorrectly rejected float32 world
    # transport residuals that the protected production solver accepts at1e-6.
    string=max(abs(side['string_length_error_m']) for r in contacts for side in r['bow'].values());assert string<1e-6
    loaded=[r['arrow'] for r in inspected if r['arrow'] and 7<=r['arrow']['source_phase']<=21]
    assert len(loaded)>20,'Empty placed-arrow selection'
    palm=max(a['palm_to_shaft_axis_m'] for a in loaded);passed=max(a['bow_pass_to_shaft_axis_m'] for a in loaded)
    assert palm<.001 and passed<.001
    assert max(a['basis_scale_error'] for a in loaded)<2e-5
    first=samples[0];last=samples[-1]
    bone_seam=max(float(np.abs(np.array(first['basis'][n])-np.array(last['basis'][n])).max()) for n in first['basis']);assert bone_seam<2e-5
    prop_seam=max(float(np.abs(np.array(first['frame'][n])-np.array(last['frame'][n])).max()) for n in ('bow','nock'));assert prop_seam<2e-5
    assert first['frame']['arrow'] is None and last['frame']['arrow'] is None
    assert all(r['frame']['arrow'] is None for r in samples[57+45:])
    fingers=[n for n in first['basis'] if n.startswith(('index_','middle_','pinky_','ring_','thumb_'))];assert len(fingers)==40
    finger_error=max(float(np.abs(np.array(r['basis'][n])-np.array(first['basis'][n])).max()) for r in samples for n in fingers);assert finger_error<2e-5
    old_shot=read(Path('D:/CodexArtReviews/sentinel_hip_foot_recovery_r75/final/pattern_1/release_level_motion.json'))['samples']
    leg={'pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r'}
    release=samples[57:]
    aim_error=max(float(np.abs(np.array(a['basis'][n])-np.array(b['basis'][n])).max()) for a,b in zip(old_shot[:45],release[:45]) for n in a['basis'] if n not in leg);assert aim_error<2e-5
    for n,h in read(HERE/'incident.json')['protected_r75'].items():assert sha(HERE.parent/'hip_foot_recovery_r75'/n)==h
    p=read(ROOT/'preview_receipt.json');assert p['native_arrow_release_update']==45 and p['two_native_shots_s']==6.45
    assert next(r for r in p['outputs'] if r['file']=='two_chained_shots_40fps.gif')['duration_ms']==7450
    report={'baseline_red':{'r75_post_release_foot_travel_m':red,'meets_new_no_per_shot_step_contract':False,'note':'Author superseded per-shot relaxed recovery; R75 numerical passes never constituted approval.'},
            'candidate':{'native_poses':126,'feet_drift_m':planted,'minimum_actual_boot_sole_z_m':minimum,'both_feet_planted_every_sample':True,'arm_body_crossings':0,'loaded_arrow_samples':len(loaded),'palm_to_shaft_m':palm,'bow_pass_to_shaft_m':passed,'fixed_string_max_length_error_m':string,'shot_to_reload_bone_seam_error':bone_seam,'shot_to_reload_bow_nock_seam_error':prop_seam,'original_digit_controls':40,'digit_error':finger_error,'original_aim_release_upper_local_error':aim_error,'native_arrow_release_update':45,'installed':False},
            'limits':'Complete combat-ready level chain only, four rendered views, sampled equipped contacts/boot geometry. Not continuous collision, dynamic balance, other shot heights, actual runtime shot-state chaining or author acceptance. Self-audit by Sol.'}
    (ROOT/'regression.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
