"""Promote only a checked complete preview; retain static and source approvals."""
import json,hashlib
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
m=read(HERE/'manifest.json')
assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
reports={n:read(HERE/n) for n in ('saved_checks.json','leg_contact_checks.json','scoped_preservation.json','unchanged_motion_checks.json','media_review.json')}
assert all(r['sha256']==m['sha256'] for r in reports.values())
assert not reports['saved_checks.json']['contact_hit_frames']
assert all(not r['leg_surface_hits'] and not r['sword_shield_surface_pairs'] for r in reports['leg_contact_checks.json']['rows'])
assert reports['scoped_preservation.json']['protected_categories_equal'] and reports['unchanged_motion_checks.json']['maximum_matrix_error']<3e-5
assert reports['media_review.json']['status']=='complete_frame_sequence_review'
views=['front_quarter','side','rear_quarter','sword_side']
m.update(status='Complete walking loop with author-approved R89 shield carry; full sampled equipped and preservation checks and four-angle frame review complete. Author full-walk review pending.',author_review='pending_complete_walk',preview_gifs=[str(Path(m['raw_render_root'])/'review'/f'vanguard_walk_{v}_r90.gif') for v in views])
write(HERE/'manifest.json',m)
p=HERE.parent/'CURRENT_REVIEW.json';d=read(p)
d['sword_walk_review_r90']={k:m[k] for k in ('scene','sha256','rig','action','status','preview_gifs','author_review')}
d['sword_walk_review_r90'].update(manifest='walk_r90/manifest.json',installed_in_game=False,native_export_migration_done=False)
d['running_animation_direction']={'author_direction':'Use sprint, not jog, for running.','source_candidate':'UAL1 Sprint_Loop','status':'Separate action; source discovered, full equipped sprint not yet prepared.'}
write(p,d)
casepath=REPO/'art/reference_workflow/cases/vanguard-walk-r90';casepath.mkdir(parents=True,exist_ok=True)
case={'schema':'byzantine_animation_case/1','created_utc':datetime.now(timezone.utc).isoformat(),'unit':'vanguard','request':'Show complete walking with approved R89 arm pose; use sprint, not jog, for the later running action.','scope':'complete_action','action_family':'sword_shield','source_resolution':{'scene':m['source_scene'],'sha256':m['source_sha256'],'reason':'Preserved R87 walk and right-arm swing plus explicitly accepted R89 coupled left-arm pose.'},'approved_carry':m['approved_carry'],'candidate':{'path':m['scene'],'sha256':m['sha256']},'allowed_changes':['Apply accepted R89 local upperarm_l/lowerarm_l/hand_l pose across complete R87 walk.'],'protected_details':['Approved throw','Original fists/meshes/UVs/weights/materials/images','Original shield and sword sockets','R87 full lower-body gait and right-arm sword swing','Original guarded native rig'],'required_views':views,'required_phases':['left_support','right_swing','right_support','left_swing','loop_seam'],'measurements':[f'art/vanguard/animation_review/walk_r90/{n}' for n in reports if n!='media_review.json'],'visual_review':reports['media_review.json'],'author_review':{'status':'pending_complete_walk','candidate_sha256':m['sha256']}}
write(casepath/'case.json',case)
(casepath/'NEXT.md').write_text('# Vanguard R90 full walk\n\nReview the complete loop before native-rig migration or export. R89 static pose is accepted; full walking approval remains separate. Sprint, not jog, is the next running action. No game installation.\n')
print('R90 complete walk previews recorded; author review pending; sprint direction preserved.')
