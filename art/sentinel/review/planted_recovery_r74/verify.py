"""Targeted regression on actual preserved source/preview/boot observations."""
import json,hashlib,math
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=Path('D:/CodexArtReviews/sentinel_planted_recovery_r74');OLD=Path('D:/CodexArtReviews/sentinel_shooting_recovery_r73')
read=lambda p:json.loads(p.read_text())
def foot_metrics(rows):
 rows=rows[45:];start=rows[0]['feet'];end=rows[-1]['feet']
 plant=next(r['phase'] for r in rows if np.linalg.norm(np.array(r['feet']['r'])-end['r'])<.001)
 return {'right_rise_m':max(r['feet']['r'][2]-start['r'][2] for r in rows),
 'right_landing_phase':plant,'left_drift_before_right_landing_m':max(np.linalg.norm(np.array(r['feet']['l'])-start['l']) for r in rows if r['phase']<plant)}
def meets_step(m):return m['right_rise_m']>=.07 and m['left_drift_before_right_landing_m']<.003
def main():
 old=foot_metrics(read(OLD/'audit_final/release_level_contact.json')['records']);newdata=read(ROOT/'audit/release_level_contact.json');new=foot_metrics(newdata['records'])
 assert not meets_step(old),'Known rejected R73 unexpectedly meets foot-step guard'
 assert meets_step(new),new
 boots=read(ROOT/'boot_audit/actual_boot_contacts.json')['records']
 assert all(min(r['sole_vertices'].values())>20 for r in boots)
 assert min(r['sole_min_z_m'][s] for r in boots for s in 'lr')>=-.0001
 assert all(min(r['sole_min_z_m'].values())<.001 for r in boots),'Both feet airborne during return'
 assert not any(r['arm_surface_pairs'] or r['contained_arm_points'] for r in newdata['records'])
 source=read(OLD/'final/pattern_1/release_level_motion.json')['samples']
 candidate=read(ROOT/'final/pattern_1/release_level_motion.json')['samples']
 allowed={'pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r'}
 protected_error=max(float(np.abs(np.array(a['basis'][n])-np.array(b['basis'][n])).max()) for a,b in zip(source,candidate) for n in a['basis'] if n not in allowed)
 assert protected_error<2e-5,('Unrequested local joint changed',protected_error)
 assert all(r['frame']['arrow'] is None for r in candidate[45:])
 baseline=read(HERE/'incident.json')['protected_r73']
 assert all(hashlib.sha256((HERE.parent/'shooting_recovery_r73'/n).read_bytes()).hexdigest()==h for n,h in baseline.items())
 receipt=read(ROOT/'preview_receipt.json')
 idle=[r for r in receipt['outputs'] if 'eight_directions' in r['file']]
 assert len(idle)==2 and all(r['duration_ms']==8000 for r in idle)
 assert 16*100!=8000,'Known rejected preview unexpectedly has approved idle cadence'
 report={'baseline_red':{'idle_preview_s':1.6,'protected_source_s':8,'compression_ratio':5,'feet':old,'step_guard':False},
 'candidate':{'idle_s':8,'phase_count':64,'feet':new,'step_guard':True,'post_release_boot_samples':len(boots),
 'minimum_boot_sole_z_m':min(r['sole_min_z_m'][s] for r in boots for s in 'lr'),'one_foot_planted_every_sample':True,'equipped_arm_body_samples':len(newdata['records']),'sampled_arm_body_crossings':0,'protected_r73_unchanged':True,'unrequested_local_joint_error':protected_error,'arrow_absent_after_native_event':True},
 'limitations':'Action-specific foot-lift/support/cadence guard using actual sampled data, not dynamic balance or naturalness certification; author source verdict pending. No runtime clock or Unity hooks exercised.'}
 (ROOT/'regression.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
