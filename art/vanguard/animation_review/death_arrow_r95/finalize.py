"""Record checked complete preview; never infer author approval or installation."""
import json,hashlib
from pathlib import Path
from datetime import datetime,timezone
from PIL import Image
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
m=read(HERE/'manifest.json');assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
checks=read(HERE/'saved_checks.json');assets=read(HERE/'preservation.json');media=read(HERE/'media_review.json')
assert all(x['sha256']==m['sha256'] for x in (checks,assets,media))
assert not checks['contact_hit_frames'] and min(checks['minimum_floor_m'].values())>=-.001
assert not assets['original_asset_differences'] and media['status']=='complete_phase_sequence_review'
views=('front_quarter','side','rear_quarter');paths=[]
for view in views:
 r=read(HERE/f'{view}_receipt.json');assert r['sha256']==m['sha256'] and r['indices']==list(range(24))
 p=Path(m['raw_render_root'])/'review'/f'vanguard_arrow_death_{view}_r95.gif';im=Image.open(p);assert im.n_frames==24;paths.append(str(p))
assert m['equipment_settle']['shield']['held_from_frame']==44
m.update(preview_gifs=paths,status='Complete three-angle guided ragdoll arrow-death preview checked; author review pending. Not exported or installed.',author_review='pending_complete_arrow_death',kit='sword_shield_default',shield_guidance='Post-release +0.4m outward translation clears falling feet; post-impact equipment settle supersedes late Bullet wobble.')
write(HERE/'manifest.json',m)
p=HERE.parent/'CURRENT_REVIEW.json';d=read(p);d['arrow_death_review_r95']={k:m[k] for k in ('scene','sha256','rig','action','status','preview_gifs','author_review','source_scene','source_sha256','body_method','equipment_method','shield_guidance')};d['arrow_death_review_r95'].update(manifest='death_arrow_r95/manifest.json',installed_in_game=False,native_export_migration_done=False);write(p,d)
case=REPO/'art/reference_workflow/cases/vanguard-arrow-death-r95';case.mkdir(parents=True,exist_ok=True)
write(case/'case.json',dict(schema='byzantine_animation_case/1',created_utc=datetime.now(timezone.utc).isoformat(),unit='vanguard',action_family='arrow_death',author_request="Ok, let's see it. Use ragdolls and guidance. We have done many of these now.",source_appearance=dict(path=m['source_scene'],sha256=m['source_sha256'],reason='Approved R90 current-model carry/appearance; unchanged preservation checkpoint.'),source_motion=dict(path=m['physics_source'],sha256=m['physics_source_sha256'],method=m['body_method'],provenance='Hoplite R2 guided UAL1 Death01 onset and constrained Bullet bake; R4 notes protect approved ranged R2. Adaptation independently checked; source is not evidence of universal quality.'),candidate=dict(path=m['scene'],sha256=m['sha256'],rig=m['rig'],action=m['action']),allowed_changes=['New arrow death action','Original carry-arm blend into physical source fall','New Bullet equipment drops with outward shield guide','Death-only upper-belt-anchored sheath fit','Smaller chest arrow and late blood pool'],protected=['Original meshes, UVs, weights, materials/images, mounts, rest bones/scales and fingers','All earlier approved scenes and actions','Runtime code, atlases and installation'],visual_review=media,checks=['saved_checks.json','preservation.json'],author_review=m['author_review'],limits='Sampled floor and named surface checks; no continuous mesh/anatomical certification. Body uses prior physics bake; equipment newly simulated and guided.'))
(case/'NEXT.md').write_text('# R95 pending author review\n\nReview all three complete arrow-death GIFs, especially release, impact and final equipment/corpse pose. Preserve R90 and R95 scenes. No export, installation or other action approval inferred. Apply only the next author correction.\n')
p=REPO/'art/vanguard/APPROVALS.md';s=p.read_text();row='| Arrow death, current armor with guided ragdoll and equipment drops | PROPOSED | animation_review/death_arrow_r95/manifest.json, scene SHA256 '+m['sha256']+' | Full three-angle preview pending author verdict | Author review, native migration, export and in-game review |'
if '| Arrow death, current armor with guided ragdoll and equipment drops |' not in s:p.write_text(s.rstrip()+'\n'+row+'\n')
p=HERE.parent/'GAME_STATE_CHECKLIST.md';s=p.read_text(encoding='utf-8');lines=s.splitlines()
for i,line in enumerate(lines):
 if line.startswith('| Arrow death |'):
  lines[i]='| Arrow death | 1752–1943 | Legacy export exists; complete current-model R95 guided-ragdoll preview pending author review | Review displayed R95; then native export and in-game QA. Existing game sounds retained |'
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('R95 complete review recorded; no author approval or installation inferred.')
