"""Portable hashes and explicit review scope; private binaries stay outside Git."""
import argparse
import hashlib
import json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--private',type=Path,required=True)
p.add_argument('--downloads',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
a=p.parse_args()
root=Path(__file__).resolve().parent
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
receipt=lambda path:dict(sha256=sha(path),bytes=path.stat().st_size)
candidate=a.private/'pickup-c'
audit=json.loads((candidate/'audit.json').read_text())
support=json.loads((candidate/'support-check.json').read_text())
assets=json.loads((candidate/'assets.json').read_text())
media=json.loads((candidate/'review/media.json').read_text())
reports={}
for name in ('source-inspection.json','flank-inspection.json','storage-a/storage.json',
             'pickup-a/pickup.json','pickup-a/pose-failure-diagnostic.json','pickup-a/motion-jump.json',
             'pickup-a/pickup_recipe_a.py','pickup-b/pickup_recipe_b.py',
             'pickup-b/pickup.json','pickup-b/motion-jump.json','pickup-c/pickup.json',
             'pickup-c/motion-jump.json','pickup-c/audit.json','pickup-c/support-check.json',
             'pickup-c/assets.json','pickup-c/review-raw/render.json','pickup-c/review/media.json'):
    reports[name]=receipt(a.private/name)
inputs={p.name:receipt(p) for p in root.iterdir() if p.suffix in ('.py','.md')}
for name in ('mounted_posture_r14/fit.py','mount_clearance_r27/render.py',
             'mount_clearance_r27/compose.py','mount_clearance_r27/assets.py','mount_belt_r26/angle_approval.json'):
    inputs[name]=receipt(root.parent/name)
files={name:receipt(a.downloads/name) for name in ('Crusader_Shield_Resting_R28.png',
        'Crusader_Mount_R28.gif','Crusader_Mount_R28_Rear_Right.gif')}
data=dict(state='PROPOSED',author_review='Pending',baseline_author_report='R27 shield floats instead of resting on horse',
    baseline_commit='de329f76',source_sha256=audit['source_sha256'],
    review_candidate_sha256=audit['candidate_sha256'],whole_action_authority_promoted=False,
    selected_look=dict(cross='templar',pattern='team_on_white',shield='cataphract_kite_no_boss',coat='White',finish='gold',team=1),
    protected_approval='R26 seated standing-relative belt angle only; commit 95354a78',
    allowed='Stored rigid shield fitting plus three left-arm rotations at frames 84-110',
    stored_support=dict(baseline_gap_m=support['baseline']['minimum_distance_m'],
        candidate_gap_m=support['candidate']['minimum_distance_m'],
        contact_object=support['candidate']['contact_object'],support_object=support['candidate']['support_object'],
        regression=[support[k]['storage_fit_pass'] for k in ('baseline','candidate','injected_floating')]),
    preservation={k:v for k,v in audit.items() if k not in ('surfaces','limitations')},
    material_image_check=assets,body_cloth_contact_gate='Unresolved: 22 integer phases with board/body or garment crossings; intended hand contact not excluded',
    failed_trials=dict(A='57.84-degree endpoint snap',B='77.25-degree interpolated bend-pole flip'),
    palette=receipt(a.palette),inputs=inputs,private_reports=reports,downloads=files,
    review_coverage=dict(frames=media['frames'],views=media['views'],renderer=media['renderer'],
        timing=media['timing'],opened='Every decoded frame in 12 paginated sheets, pickup neighborhood, and static three-view storage proof'),
    deferred=['Shield/cloth clearance and inherited mantle/cape folds','Other two shield stow fits',
              'Dismount adaptation','Early grey moving appearance','Native game timing and export/install'],
    no_live_physics=True,no_game_or_desktop=True,no_export_or_install=True)
output=root/'manifest.json'
output.write_text(json.dumps(data,indent=2)+'\n')
assert output.stat().st_size<50000
print(output.stat().st_size,flush=True)
