"""Freeze portable evidence only after all saved checks and complete views exist."""
import hashlib, json
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4]
OUT=ROOT/'art/varangian/review/sword_horizontal_speed_r6'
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
retime=json.loads((OUT/'retime_checks.json').read_text())
assert retime['candidate_sha256']==digest and retime['key_values_and_interpolation_unchanged']
assert set(media)=={'quarter','side','game'}
count=r['frames'][1]-r['frames'][0]+1
assert all(x['candidate_sha256']==digest and x['frames']==count for x in media.values())
video=json.loads((OUT/'video_checks.json').read_text())
assert set(video)==set(media)
assert all(x['candidate_sha256']==digest and x['constant_fps']==30 and x['decoded_timing_table_sample_count']==count for x in video.values())
for name in ('manifest.json','timing_map.json','baseline_continuity.json','motion_checks.json','retime_checks.json','saved_checks.json','cameras.json','media_receipt.json','video_receipt.json','video_checks.json'):
    (HERE/name).write_bytes((OUT/name).read_bytes())
(HERE/'body_equipment_probe.json').write_bytes((OUT/'equipment_probe.json').read_bytes())
print('FROZEN',digest,count,'frames per complete view')
