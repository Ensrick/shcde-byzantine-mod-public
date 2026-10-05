"""Record the complete checked R92 preview, with author acceptance still pending."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
m=read(HERE/'manifest.json');assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
if (HERE/'approval.json').exists():
 assert read(HERE/'approval.json')['scene_sha256']==m['sha256']
 print('Existing author approval retained; refusing to reset this approved preview to pending.')
 raise SystemExit(0)
names=('ground_clearance.json','source_motion_checks.json','saved_checks.json','leg_contact_checks.json','scoped_preservation.json','media_review.json');checks={n:read(HERE/n) for n in names}
assert all(d['sha256']==m['sha256'] for d in checks.values())
assert checks['source_motion_checks.json']['maximum_matrix_error']<3e-5 and checks['source_motion_checks.json']['protected_local_maximum_error']<3e-5
assert not checks['saved_checks.json']['contact_hit_frames'] and min(checks['ground_clearance.json']['minimums'].values())>=-.005
assert all(not r['leg_surface_hits'] and not r['sword_shield_surface_pairs'] for r in checks['leg_contact_checks.json']['rows'])
assert checks['scoped_preservation.json']['protected_categories_equal'] and checks['media_review.json']['status']=='complete_frame_sequence_review'
views=('front_quarter','side','rear_quarter','sword_side')
m.update(status='Complete sprint correction checked and reviewed from four angles; author review pending.',author_review='pending_complete_sprint',preview_gifs=[str(Path(m['raw_render_root'])/'review'/f'vanguard_sprint_{v}_r92.gif') for v in views]);write(HERE/'manifest.json',m)
p=HERE.parent/'CURRENT_REVIEW.json';d=read(p)
d['sword_sprint_review_r92']={k:m[k] for k in ('scene','sha256','rig','action','status','preview_gifs','author_review')}
d['sword_sprint_review_r92'].update(manifest='sprint_guard_r92/manifest.json',installed_in_game=False,native_export_migration_done=False)
d['running_animation_direction'].update(status='R92 reduces torso lean and steadies guarded shield; complete four-angle author review pending; R91 sword-arm local motion preserved.');write(p,d)
p=REPO/'art/reference_workflow/cases/vanguard-sprint-guard-r92/case.json';d=read(p)
d.update(candidate=dict(path=m['scene'],sha256=m['sha256']),required_views=list(views),visual_review=checks['media_review.json'],measurements=[f'art/vanguard/animation_review/sprint_guard_r92/{n}' for n in names if n!='media_review.json'],author_review=dict(status='pending_complete_sprint',candidate_sha256=m['sha256']))
write(p,d)
(p.parent/'NEXT.md').write_text('# Vanguard R92 sprint correction\n\nReview the four full-cycle GIFs linked in the manifest. Author liked the R91 sword-arm swing, which is preserved locally. This round reduces upper-body lean and shield rotation. Full sprint approval remains pending. R90 walking stays accepted. No native migration, sprites or installation before review.\n')
print('R92 complete preview recorded; author review pending.')
