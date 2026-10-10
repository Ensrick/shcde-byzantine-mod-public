"""Final local evidence gate, only after actual image inspection."""
from pathlib import Path
import json,hashlib,datetime
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();I=json.loads((H/'intake.json').read_text());S=json.loads((H/'scene_receipt.json').read_text());A=json.loads((H/'render_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text());V=json.loads((H/'inspection_notes.json').read_text());C=json.loads((H/'saved_contacts.json').read_text());B=json.loads((H/'render_bow_checks.json').read_text());K=json.loads((H/'case.json').read_text())
assert sha(S['scene'])==S['scene_sha256']==M['scene_sha256']==A['scene_sha256']==C['scene_sha256']==B['scene_sha256']
assert len(S['reopened_checks'])==65 and not any(r['failed'] for r in S['reopened_checks']);assert len(S['saved_half_phase_comparisons'])==65
assert len(C['checks'])==65 and not C['failed'];assert len(B['checks'])==33 and not B['failed_samples'];assert len(A['render_pose_checks'])==96
assert not any(r['edge_pixels'] for r in M['framing_checks'])
expected={str(Path(p).resolve()) for p in M['inspection_sheets']};assert expected<={str(Path(p).resolve()) for p in V['inspected_paths']};assert all(Path(p).is_file() for p in V['inspected_paths'])
for p,h in M['native_png_sha256'].items():assert sha(p)==h
for r in M['outputs']:assert sha(r['file'])==r['sha256'] and r['frames']==64 and r['duration_ms']==1600 and r['bytes']<5_000_000
for p,h in K['recipe_sha256'].items():assert sha(H/p)==h,('changed executed recipe',p)
assert sha(I['source_scene'])==I['source_sha256'];assert sha(I['gait_source'])==I['gait_sha256']
for p,h in I['dependency_hashes'].items():assert sha(p)==h,('changed source dependency',p)
report=dict(state='READY FOR AUTHOR NATIVE REVIEW; not accepted/exported/installed',scene=S['scene'],sha256=S['scene_sha256'],checks=dict(saved_whole_half_phases=65,visible_shield_chest_horse_and_armor_leg_samples=65,render_only_detailed_bow_samples=33,production_native_view_frames=96,protected_fingers=S['protected_fingers'],original_meshes=S['original_meshes'],original_materials=S['original_materials'],original_actions=S['original_actions']),source_motion='Original human-authored Quaternius CC0 Walk, local Horse_Walk registration;32 phases/.8s.',reviewer='Sol self-review of static complete phase sheets and actual decoded GIF snapshots; interactive animated playback not observed',review_paths=V['inspected_paths'],limits='Representative ruddy/gold/red-team lance only. Existing approved skinned barding retained; no new cloth solve. Finite surface tests exclude continuous/containment claims. User movement verdict remains necessary.',remaining=I['remaining_requests']+' Saber slow carry/current saber gallop and final sprites/native assignment/live acceptance remain open.',installed=False)
(H/'review_receipt.json').write_text(json.dumps(report,indent=2));print('## native walking review evidence gate passed')
