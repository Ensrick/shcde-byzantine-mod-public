"""Freeze review evidence and prepare an isolated commit of owned Lord rows."""
from pathlib import Path
import json,hashlib,sys,shutil
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent
root=Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29');downloads=Path('C:/Users/danjo/Downloads/Lord_Skirt_R29')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
restore=read(root/'restored_v1/restore.json');fit=read(root/'attachment_v1/attachment.json');audit=read(root/'audit_attachment_v1/audit.json');render=read(root/'review_attachment_v1/render.json');media=read(downloads/'MEDIA.json');visual=read(own/'VISUAL_REVIEW.json')
assert fit['candidate_sha256']==audit['candidate_sha256']==render['source_sha256']==media['sha256']==sha(fit['candidate'])==visual['candidate_sha256']
assert audit['max_original_lower_panel_motion_error_m']==0 and audit['protected_lower_panel_vertices']==1192
assert audit['native_guard_checks']==241 and audit['protected_panel_motion_frames']==121
assert audit['failed_R28_regression']['status']=='RED' and all(t['rejected'] for t in audit['rejection_tests'])
assert visual['reviewed_complete_views']==['quarter','left_side','rear'] and visual['frames_per_view']==60
for n,h in media['files'].items():assert sha(downloads/n)==h
contacts={}
for folder in ['inspection_v2','inspection_attachment_v1']:
    r=read(root/folder/'inspection.json')
    contacts[folder]={n:max(x['contact_regions'][n]['triangle_pairs'] for x in r['samples']) for n in r['samples'][0]['contact_regions']}
receipt=dict(status='PROPOSED R29 SKIRT RESTORATION AND UPPER ATTACHMENT; AUTHOR REVIEW PENDING',date='2026-10-11',candidate=fit['candidate'],candidate_sha256=fit['candidate_sha256'],source_authority={'original_skirt':{'scene':audit['original_source'],'sha256':audit['original_sha256'],'commit':'f6a817f0ba','state_file':str(root/'audit_attachment_v1/original_skirt_authority.json'),'state_file_sha256':sha(root/'audit_attachment_v1/original_skirt_authority.json')},'held_carry_and_other_parts':{'scene':audit['failed_source'],'sha256':audit['failed_sha256'],'commit':'a0d67a7eb8','carry_author_review':'pending','skirt_verdict':'rejected'}},restoration=restore,attachment=fit,checks=audit,diagnostic_contact_maxima=contacts,visual_review=visual,render=render,media=media,recipes={p.name:sha(p) for p in sorted(own.glob('*.py'))},limits='Original skirt raw shape/UV/topology/materials and lower-panel source motion restored. Upper skin changes only. Existing hidden layered overlaps and source deformation are not full garment clearance. Other parts/actions held, not newly approved. Cape hidden/preserved pending equipped rebake. No sprite export, game installation or desktop/game control.')
receipt['dependencies']={n:sha(repo/n) for n in ['art/lord/varangian_base/arm_reset_r26/guard.py','art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py','art/tools/gear_kit.py','art/hoplite/sprites/render_sprites.py','art/hoplite/sprites/sprite_config.json','art/lord/varangian_base/game_team_tint.py']}
receipt['guard_authority_inputs']={str(p):sha(p) for p in [Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json')]}
receipt['inherited_asset_provenance']=read(repo/'art/lord/varangian_base/arm_reset_r26/PROPOSED_REVIEW.json')['original_cc0_assets']
(own/'PROPOSED_REVIEW.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
(own/'REJECTED_R28.json').write_text(json.dumps(dict(status='AUTHOR REJECTED R28 SKIRT',date='2026-10-11',candidate=audit['failed_source'],sha256=audit['failed_sha256'],commit='a0d67a7eb8',author_words="It looks like you completely removed the skirt's ability to move with the legs and shrunk it and ruined it",diagnosis='Shape shrink/compression and broad lumbar transfer plus thigh cap sacrificed original skirt behavior. Previous preservation check excluded those fields. Failure is implemented guard RED; failed source preserved. Tucked carry remains separate pending review.'),indent=2),encoding='utf-8')
shutil.copyfile(own/'PROPOSED_REVIEW.json',downloads/'REVIEW.json');shutil.copyfile(own/'README.md',downloads/'README.md')
summary='R28 skirt REJECTED2026-10-11: shrinking/compression and thigh cap suppressed original leg follow. R29 PROPOSED native complete quarter/side/rear carry-walk review restores exact R27 original skirt geometry/UV/materials and 1,192 lower-panel source skin/trajectories; max original-motion error zero over121 phases. Upper attachment weights only, no coordinate/scale edit or thigh cap. Actual failed R28 and injected shrink/leg-cap probes rejected; 241 source arm/fist/wrist/clavicle safeguards; other tracked meshes/bindings/actions/materials unchanged. Full60-frame/two-second loops in Downloads/Lord_Skirt_R29. Source-panel deformation and concealed layer overlaps remain; author verdict pending. Failure analysis, primary-source research and repeatable per-correction protocol in skirt_restore_r29/. No new cape solve/export/install.'
cloth='R29 skirt correction preserves hidden existing cape replays; fresh equipped cloth bake remains pending accepted fitting. No cloak improvement claimed. See skirt_restore_r29/PROPOSED_REVIEW.json and LORD_CHANGE_PROTOCOL.md.'
data=read(repo/'PROJECT_WORK_ITEMS.json');lord=next(d for d in data['deliverables'] if d['id']=='U-LORD');rows=[]
for ident,note in [('U-LORD-01',summary),('U-LORD-02',summary),('U-LORD-03',cloth)]:
    item=next(i for i in lord['items'] if i['id']==ident);old='"evidence": '+json.dumps(item['evidence'],ensure_ascii=False)+',';item['evidence']+=' '+note;new='"evidence": '+json.dumps(item['evidence'],ensure_ascii=False)+',';rows.append(dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[old,new]]))
sys.path.insert(0,str(repo/'tools'));import project_work_items as wi
generated=wi.render(data);generated=generated.decode() if isinstance(generated,bytes) else generated
issue_lines=(repo/'ISSUES.md').read_text(encoding='utf-8').splitlines()
for ident in ['U-LORD-01','U-LORD-02','U-LORD-03']:
    old=next(x for x in issue_lines if x.startswith('| '+ident+' - '));new=next(x for x in generated.splitlines() if x.startswith('| '+ident+' - '));rows.append(dict(path='ISSUES.md',after=None,text='',replace=[[old,new]]))
check=(repo/'art/lord/varangian_base/CHECKLIST.md').read_text(encoding='utf-8').splitlines();old=next(x for x in check if x.startswith('| 2 | Armed walk |'));new=old[:-1].rstrip()+'; R28 skirt rejected. [R29 full skirt restoration and original leg motion](skirt_restore_r29/PROPOSED_REVIEW.json) PROPOSED three-angle full walk; upper attachment only, protected-source regression checks and [correction protocol](skirt_restore_r29/LORD_CHANGE_PROTOCOL.md); author verdict/equipped cloth pending |';rows.append(dict(path='art/lord/varangian_base/CHECKLIST.md',after=None,text='',replace=[[old,new]]))
claim=next(x for x in (repo/'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if x.startswith('| 2026-10-10 | Sol (Codex, Lord chat) | Restore Lord skirt R29 |'))
rows.append(dict(path='WORK_LOG.md',after=None,text=claim));rows.append(dict(path='WORK_LOG.md',after=None,text='- Sol 2026-10-11 RESULT: '+summary,replace=[[claim,'~~'+claim+'~~']]))
whole=[str(p.relative_to(repo)).replace('\\','/') for p in sorted(own.iterdir()) if p.is_file() and (p.suffix in ['.py','.json','.md'] or p.name=='.gitignore')]
commit=root/'commit_v1';commit.mkdir(exist_ok=False)
(commit/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2),encoding='utf-8')
(commit/'message.txt').write_text('art(lord): restore skirt articulation and guard against regression\n\nRestore original skirt size and evaluated lower-panel motion.\nUpper attachment only; retain tucked carry and other native parts.\nProve failed-source rejection and full three-view native review.\nDocument failure causes, research and mandatory correction loop.\nAuthor review and equipped cloth pending; no export or install.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print(json.dumps(dict(status=receipt['status'],candidate=receipt['candidate'],commit_spec=str(commit/'spec.json')),indent=2))
