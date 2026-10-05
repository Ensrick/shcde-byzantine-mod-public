"""Record this static checkpoint and the author's explicit R88 rejection."""
import json,hashlib
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=read(HERE/'manifest.json');assert sha(m['scene'])==m['sha256']
checks=read(HERE/'quick_checks.json');assert checks['sha256']==m['sha256'] and checks['samples']==1 and not checks['contact_hit_frames']
appearance=read(HERE/'scoped_preservation.json');assert appearance['sha256']==m['sha256'] and appearance['protected_categories_equal']
legs=read(HERE/'leg_contact_checks.json');assert legs['sha256']==m['sha256'] and legs['samples']==1 and all(not r['leg_surface_hits'] and not r['sword_shield_surface_pairs'] for r in legs['rows'])
stills=[str(Path(m['raw_render_root'])/'review'/f'pose_{v}_r89.png') for v in ('front','shield_side','rear','sword_side')]
assert all(Path(p).is_file() for p in stills)
m.update(status='Static elbow-down pose checkpoint, equipped surface and protected-appearance checks passed; author review pending. Full walk is not rebuilt.',author_review='pending',preview_stills=stills)
write(HERE/'manifest.json',m)
write(HERE/'media_review.json',{'candidate_sha256':m['sha256'],'kind':'single_pose_four_views','stills':[{'path':p,'sha256':sha(p)} for p in stills],'reviewer':'Codex','observations':['Upper arm slopes downward and elbow is below shoulder, rather than at shoulder height.','Original shield forearm direction and mounts retained; shield remains upright.','Original armor, original fists and sword grip retained.'],'limits':['Static frame 1 only; no full walk, native sprites, installation or author approval.','Named equipped surface checks and data preservation do not certify anatomy or continuous collision.']})
reject='Author rejected R88: shield-side bicep remains at approximately a right angle to the torso/shoulder; upper arm must come down instead of merely translating the hand.'
old=read(HERE.parent/'walk_r88/manifest.json');old.update(status=reject,author_review='rejected_upper_arm_direction');write(HERE.parent/'walk_r88/manifest.json',old)
pointer=HERE.parent/'CURRENT_REVIEW.json';d=read(pointer);d['sword_walk_review_r88']['status']=reject
d['sword_walk_review_r89']={k:m[k] for k in ('scene','sha256','rig','action','status','preview_stills')}
d['sword_walk_review_r89'].update(manifest='walk_r89/manifest.json',installed_in_game=False,native_export_migration_done=False,scope='static_pose_checkpoint')
write(pointer,d)
oldcase=REPO/'art/reference_workflow/cases/vanguard-walk-r88/case.json';c=read(oldcase);c['author_review'].update(status='rejected',evidence='User: The bicep is at a 90 degree angle vertically with the shoulder. That is not what I want.');c['visual_review']['limits'].append(reject);write(oldcase,c)
newcase=REPO/'art/reference_workflow/cases/vanguard-walk-r89';newcase.mkdir(parents=True,exist_ok=True)
write(newcase/'case.json',{'schema':'byzantine_animation_case/1','created_utc':datetime.now(timezone.utc).isoformat(),'unit':'vanguard','request':'Lower the shield-side bicep/elbow; do not keep the upper arm horizontal. Review static pose before rebuilding the walk.','action_family':'sword_shield','scope':'static_pose_checkpoint','source_resolution':{'scene':m['source_scene'],'sha256':m['source_sha256'],'reason':'Preserved R87 walk and sword-arm swing; R88 upper-arm direction rejected.'},'candidate':{'path':m['scene'],'sha256':m['sha256']},'allowed_changes':['Left upper-arm/elbow relationship and hinge-consistent forearm; original wrist/fingers and equipment sockets retained.'],'protected_details':['R85 approved throw','R87 full gait and sword-arm motion','Original meshes, skin weights, UVs, materials and packed images','Original native skeleton and controls'],'required_views':['front','shield_side','rear','sword_side'],'required_phases':['frame_1_pose_only'],'evidence':['art/vanguard/animation_review/walk_r89/media_review.json'],'measurements':['art/vanguard/animation_review/walk_r89/quick_checks.json','art/vanguard/animation_review/walk_r89/leg_contact_checks.json','art/vanguard/animation_review/walk_r89/scoped_preservation.json'],'author_review':{'status':'pending','candidate_sha256':m['sha256']}})
(newcase/'NEXT.md').write_text('# Vanguard R89 elbow-down pose\n\nReview the static shoulder/elbow relationship before applying it across the R87 walk. Preserve its accepted sword-arm swing and full gait. Recheck the complete equipped loop before any native-rig migration or sprite export. Nothing installed.\n')
print('R89 static checkpoint recorded; R88 author rejection explicit.')
