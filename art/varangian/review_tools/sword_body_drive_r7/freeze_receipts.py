"""Freeze portable evidence only after all saved checks and complete views exist."""
import hashlib, json
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4]
OUT=ROOT/'art/varangian/review/sword_body_drive_r7'
HERE=Path(__file__).absolute().parent
r=json.loads((OUT/'manifest.json').read_text())
digest=hashlib.sha256((OUT/r['candidate']).read_bytes()).hexdigest()
assert digest==r['candidate_sha256'] and r['state']=='PROPOSED'
motion=json.loads((OUT/'motion_checks.json').read_text())
checks=json.loads((OUT/'saved_checks.json').read_text())
media=json.loads((OUT/'media_receipt.json').read_text())
assert motion['candidate_sha256']==checks['candidate_sha256']==digest
assert not motion['continuity']['stop_then_restart_windows']
assert not checks['protected_mesh_changes']
drive=json.loads((OUT/'drive_checks.json').read_text())
assert drive['candidate_sha256']==digest and drive['protected_basis_max_error']<1e-5
assert drive['native_leg_length_max_error_m']<1e-4 and drive['left_ankle_max_guard_displacement_m']<.001
assert max(drive['planted_sampled_sole_z_difference_m'].values())<.015
assert drive['candidate']['right_ankle_forward_m']>drive['source']['right_ankle_forward_m']+.15
assert drive['candidate']['delivery_shoulder_yaw_span_deg']>drive['source']['delivery_shoulder_yaw_span_deg']+25
assert checks['actual_surface_coverage'] and all(x['vertices']>0 and x['triangles']>0 for x in checks['actual_surface_coverage'].values())
assert set(media)=={'quarter','side','game'}
count=r['frames'][1]-r['frames'][0]+1
assert all(x['candidate_sha256']==digest and x['frames']==count for x in media.values())
video=json.loads((OUT/'video_checks.json').read_text())
assert set(video)==set(media)
assert all(x['candidate_sha256']==digest and x['constant_fps']==30 and x['decoded_timing_table_sample_count']==count for x in video.values())
for name in ('manifest.json','build_checks.json','body_drive_checks.json','source_anatomy.json','foot_inventory.json','baseline_continuity.json','motion_checks.json','drive_checks.json','saved_checks.json','cameras.json','media_receipt.json','video_receipt.json','video_checks.json'):
    (HERE/name).write_bytes((OUT/name).read_bytes())
(HERE/'body_equipment_probe.json').write_bytes((OUT/'equipment_probe.json').read_bytes())
print('FROZEN',digest,count,'frames per complete view')
