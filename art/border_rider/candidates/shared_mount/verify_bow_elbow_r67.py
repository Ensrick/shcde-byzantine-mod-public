"""Final local receipt/media verification; no Blender or game interaction."""
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[2]/'review'/'bow_elbow_r67'
r=json.loads((root/'review_receipt.json').read_text())
assert r['checks_pass'] and len(r['checks'])==32
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for p,h in r['source_hashes'].items():assert sha(Path(p))==h,p
for p,h in r['frames'].items():assert sha(root/p)==h,p
assert len(r['frames'])==166
for x in r['checks']:
 for side in 'lr':
  e=x['elbow_contacts'][side]
  assert e['elbow_triangles']>20 and e['torso_triangles']>100 and e['torso_hull_planes']>20
  assert e['elbow_torso_pairs']==0 and e['elbow_capsule_clearance_m']>=0
 assert max(x['shield_contacts'].values())==0
 assert max(x['bow_hand_matrix_error'],x['draw_palm_error_m'],x['protected_pose_matrix_error'],x['original_fist_error_m'])<3e-6
 assert x['right_arm_audit']['hinge_plane_error_deg']<1e-3
assert any(x['arms']['r']['elbow_torso_pairs']>0 for x in r['baseline'])
m=json.loads((root/'media_receipt.json').read_text())
assert m['source_receipt_sha256']==sha(root/'review_receipt.json')
for p,v in m['gifs'].items():assert sha(root/p)==v['sha256'] and v['bytes']<5*1024*1024
metrics={
 'native_phases':32,'native_pngs':len(r['frames']),
 'minimum_capsule_clearance_m':{s:min(x['elbow_contacts'][s]['elbow_capsule_clearance_m'] for x in r['checks']) for s in 'lr'},
 'max_wrist_bend_deg':{s:max(x['physical_wrist_bend_deg'][s] for x in r['checks']) for s in 'lr'},
 'max_world_step_deg':{n:max(x['step_deg'].get(n,0) for x in r['checks']) for n in ('upperarm_l','lowerarm_l','upperarm_r','lowerarm_r','hand_r')},
 'max_original_fist_error_m':max(x['original_fist_error_m'] for x in r['checks']),
 'max_draw_palm_error_m':max(x['draw_palm_error_m'] for x in r['checks']),
 'max_left_hand_matrix_error':max(x['bow_hand_matrix_error'] for x in r['checks']),
 'max_non_arm_matrix_error':max(x['protected_pose_matrix_error'] for x in r['checks']),
 'max_string_error_m':max(x['string_error_m'] for x in r['checks']),
 'loop_arm_basis_error':max(abs(r['checks'][0]['arm_basis'][n][i][j]-r['checks'][-1]['arm_basis'][n][i][j]) for n in r['checks'][0]['arm_basis'] for i in range(4) for j in range(4)),
 'negative_baseline':r['baseline'],
}
print(json.dumps(metrics,indent=2))
(root/'verification_metrics.json').write_text(json.dumps(metrics,indent=2))
