"""Record a checked complete ladder preview, never manufacture author approval."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
m=read(HERE/'manifest.json');assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
checks={n:read(HERE/n) for n in ('saved_checks.json','scoped_preservation.json','media_review.json')}
assert all(d['sha256']==m['sha256'] for d in checks.values())
assert not checks['saved_checks.json']['contact_hit_frames'] and checks['saved_checks.json']['loop_rotation_deg']<.1
assert checks['scoped_preservation.json']['protected_categories_equal']
assert checks['media_review.json']['status']=='complete_frame_sequence_review'
views=('front_quarter','side','rear_quarter','sword_side')
m.update(status='Complete current-model ladder preview checked and inspected from four angles; author review pending.',preview_gifs=[str(Path(m['raw_render_root'])/'review'/f'vanguard_ladder_{v}_r93.gif') for v in views]);write(HERE/'manifest.json',m)
p=HERE.parent/'CURRENT_REVIEW.json';d=read(p);d['ladder_review_r93']={k:m[k] for k in ('scene','sha256','rig','action','status','preview_gifs','author_review')};d['ladder_review_r93'].update(manifest='ladder_r93/manifest.json',installed_in_game=False,native_export_migration_done=False);write(p,d)
p=REPO/'art/reference_workflow/cases/vanguard-ladder-r93/case.json';d=read(p)
d.update(candidate=dict(path=m['scene'],sha256=m['sha256']),required_views=list(views),visual_review=checks['media_review.json'],measurements=[f'art/vanguard/animation_review/ladder_r93/{n}' for n in checks if n!='media_review.json'],author_review=dict(status='pending_complete_ladder',candidate_sha256=m['sha256']))
d['allowed_changes']=['New complete action from Shared_Ladder_Climb; original finger locals/scales retained; two-rung progression; head counterpitch -20 degrees.','Derived back shield copy: remove only original arm-strap faces, preserve original arm shield. Sword sheathed with unchanged belt mounts.','Preview-only ladder mesh/material and 30-degree rigid guide/body lean.']
receipt=read(HERE/'native_reference_receipt.json')
d['human_quality_reference']=dict(role='Inspected human-authored native Archer climb, not an equipment/grip certificate',receipt='art/vanguard/animation_review/ladder_r93/native_reference_receipt.json',receipt_sha256=hashlib.sha256((HERE/'native_reference_receipt.json').read_bytes()).hexdigest(),asset=receipt['asset'],full_asset_hashed=False,inspected_full_sheets=[f'D:/Codex-art-work/shcde-byzantine-mod/vanguard-ladder-r93/native_reference/full_native_climb_f{f}.png' for f in (0,2,5)],equipment_mismatch='Native Archer retains a bow; Vanguard has free hands and back shield. Licensed pixels stay local.')
write(p,d)
(p.parent/'NEXT.md').write_text('# Vanguard ladder R93\n\nComplete four-angle current-model climb ready for author review. Both hands free, sword sheathed, derived shield on back. Review the manifest GIFs; preview climbs two rungs then resets height. Preserve R90 walk and R92 sprint. No native migration/export/installation yet. After approval, continue remaining actions individually; victory/dig still require current Hoplite-source resolution.\n')
print('Complete R93 ladder preview recorded; author review pending.')
