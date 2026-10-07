"""Repo-relative receipt for walk R1: inputs, candidates, checks, review media. Python with Pillow/NumPy, no Blender."""
import json,hashlib,sys
from pathlib import Path
import numpy as np
H=Path(__file__).absolute().parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cal=json.loads((H/'calibration.json').read_text());fit=json.loads((H/'fitted.json').read_text());out=dict(round='onehand_walk_r1',state='PROPOSED',variants={})
out['donor']=dict(cal['donor'],note='Quaternius Universal Animation Library 2, Walk_Carry_Loop; 2.0 s native cycle, the same donor as the approved Danish walk R3')
out['fit']=dict(parameters=fit['parameters'],knee_flex_range_deg=fit['knee_flex_range_deg'],worst_foot_position_m=fit['worst_foot_position_m'],worst_foot_orientation_deg=fit['worst_foot_orientation_deg'],seam_control_difference_deg=fit['seam_control_difference_deg'],arm_report=fit['arm_report'],rest_control_fit=fit['rest_control_fit'],method=fit['method'])
for k in ['sword','axe']:
 b=json.loads((H/f'build_checks_{k}.json').read_text());v=json.loads((H/f'verify_{k}.json').read_text());p=json.loads((H/f'pops_{k}.json').read_text());c=json.loads((H/f'cloth_checks_{k}.json').read_text())
 rows=v['rows'];speed={}
 for s,(a,z) in {'l':(2,26),'r':(62,86)}.items():
  cc=np.array([rows[i]['sole_centre'][s] for i in range(a,z+1)]);vel=np.diff(cc,axis=0)*60;speed[s]=dict(frames=[a/2,z/2],mean_mps=float(vel[:,1].mean()),sd_mps=float(vel[:,1].std()),lateral_sd_mps=float(vel[:,0].std()))
 cloak_pairs={kk:vv for kk,vv in v['summary']['max_crossing_pairs'].items() if kk.startswith('cloak')}
 media=[dict(file=f'onehand_walk_{k}_{n}.gif',sha256=sha(H/f'onehand_walk_{k}_{n}.gif')) for n in ['game','close','side'] if (H/f'onehand_walk_{k}_{n}.gif').exists()]
 out['variants'][k]=dict(approved_source=dict(path=cal['scenes'][k]['path'],sha256=cal['scenes'][k]['sha256']),candidate=Path(b['candidate']).name,candidate_sha256=b['candidate_sha256'],body_candidate=Path(b['body_candidate']).name,body_candidate_sha256=b['body_candidate_sha256'],
  actions=dict(rig=b['action'],props=b['prop_actions']),cloth=dict(objects=b['cloth_objects'],timeline=c['timeline'],loop=c['loop'],garments=[{x:g[x] for x in ('name','vertices','pins','mass','quality')} for g in c['garments']]),
  checks=dict(samples=v['summary']['samples'],rest_bind_max_difference=v['summary']['rest_bind_max_difference'],native_leg_guards=v['summary']['guards_validated'],sole_min_m=v['summary']['sole_min_m'],sole_max_of_min_m=v['summary']['sole_max_of_min_m'],grip_matrix_error_max=v['summary']['grip_matrix_error_max'],strap_matrix_error_max=v['summary']['strap_matrix_error_max'],loop_seam_matrix_difference=v['summary']['loop_seam_matrix_difference'],flat_stance_ground_speed=speed,max_crossing_pairs=v['summary']['max_crossing_pairs'],weapon_lowest_m=v['summary']['weapon_lowest_m'],weapon_to_leg_min_distance_m=min(r['min_distance_m'] for vv in json.loads((H/f'clearance_{k}.json').read_text()).values() for r in vv)),
  pop_detector=dict(top=p['top'][:8],seam_frame60_minus_frame0_max_m=max(p['seam_frame60_minus_frame0_max_m'].values())),media=media)
base={k:json.loads((H/f'verify_{k}_rest_baseline.json').read_text())['summary']['max_crossing_pairs'] for k in ['sword','axe']}
out['approved_rest_baseline_crossing_pairs']=base
out['limitations']=['Triangle-overlap checks at integer frames (every other half-frame sample); not continuous collision certification.','Hand-grip zone (12 cm) and forearm-strap zone (17 cm) are excluded from arm crossings; the remaining grip pairs equal the approved rest baseline.','Shield back/edge against the left upper-arm torso armour: up to 43 pairs vs 39 in the approved rest; shield/forearm bracer 104 pairs in both (strap contact).','Cloak: native Cloth, not an exact period; the last 15 loop frames are a linear cross-fade between two solved cycles.','In-place loop; runtime travel speed and cadence untested in game; no sprites, atlas or install.']
(H/'manifest.json').write_text(json.dumps(out,indent=1));print('MANIFEST_WRITTEN')
