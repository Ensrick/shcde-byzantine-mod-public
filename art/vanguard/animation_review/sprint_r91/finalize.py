"""Record a reviewed complete loop, never author approval or game installation."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
m=read(HERE/'manifest.json');assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
checks={n:read(HERE/n) for n in ('ground_clearance.json','source_motion_checks.json','saved_checks.json','leg_contact_checks.json','scoped_preservation.json','media_review.json')}
assert all(d['sha256']==m['sha256'] for d in checks.values())
assert checks['source_motion_checks.json']['maximum_matrix_error']<3e-5 and not checks['saved_checks.json']['contact_hit_frames']
assert min(checks['ground_clearance.json']['minimums'].values())>=-.005
assert all(not r['leg_surface_hits'] and not r['sword_shield_surface_pairs'] for r in checks['leg_contact_checks.json']['rows'])
assert checks['scoped_preservation.json']['protected_categories_equal'] and checks['media_review.json']['status']=='complete_frame_sequence_review'
views=('front_quarter','side','rear_quarter','sword_side')
m.update(status='Complete Sprint_Loop adaptation checked and rendered from four angles; author review pending.',author_review='pending_complete_sprint',preview_gifs=[str(Path(m['raw_render_root'])/'review'/f'vanguard_sprint_{v}_r91.gif') for v in views]);write(HERE/'manifest.json',m)
m['right_arm_carry_adjustments']=dict(whole_upperarm_outward_degrees=10,additional_elbow_bend_degrees=35,original_hand_and_socket_preserved=True);write(HERE/'manifest.json',m)
p=HERE.parent/'CURRENT_REVIEW.json';d=read(p);d['sword_sprint_review_r91']={k:m[k] for k in ('scene','sha256','rig','action','status','preview_gifs','author_review')};d['sword_sprint_review_r91'].update(manifest='sprint_r91/manifest.json',installed_in_game=False,native_export_migration_done=False)
d['running_animation_direction'].update(status='Full UAL1 Sprint_Loop adaptation prepared as R91; multi-angle author review pending.');write(p,d)
p=REPO/'art/reference_workflow/cases/vanguard-sprint-r91/case.json';d=read(p);d['candidate']=dict(path=m['scene'],sha256=m['sha256']);d['required_views']=list(views);d['visual_review']=checks['media_review.json'];d['measurements']=[f'art/vanguard/animation_review/sprint_r91/{n}' for n in checks if n!='media_review.json'];d['author_review']=dict(status='pending_complete_sprint',candidate_sha256=m['sha256']);write(p,d)
(p.parent/'NEXT.md').write_text('# Vanguard R91 sprint review\n\nReview the four complete-loop GIFs linked in the manifest. R90 walking remains accepted and unchanged. Do not export, apply the review action directly to the guarded native rig, or install this sprint until author approval and native migration checks.\n')
print('Full sprint candidate recorded; author review pending; accepted walk retained.')
