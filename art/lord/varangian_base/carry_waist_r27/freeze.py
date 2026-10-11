"""Freeze selected native review, copy verified PNGs, plan row-owned commit."""
import json,hashlib,shutil,sys
from pathlib import Path
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent;root=Path('C:/CodexArtBackups/lord-varangian/carry_waist_r27')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
candidate=read(root/'candidate_v7/candidate.json');audit=read(root/'audit_v8/audit.json');media=read(root/'review_v4/render.json')
assert audit['static_contact_pass'] and all(audit['preserved'].values()) and all(x['rejected'] for x in audit['rejection_tests'])
assert candidate['candidate_sha256']==audit['candidate_sha256']==media['source_sha256']==sha(candidate['candidate'])
receipt=dict(status='PROPOSED STATIC CARRY AND WAIST; AUTHOR REVIEW PENDING',candidate=candidate['candidate'],candidate_sha256=candidate['candidate_sha256'],source=candidate['source'],source_sha256=candidate['source_sha256'],authority='art/lord/varangian_base/arm_reset_r26/PROPOSED_REVIEW.json',changes=['Coupled lower two-hand carry; bent elbows down/out, near-body rigid mace.','Original waist-pad/belt lumbar binding, single-user data protects old collider clones.'],checks=audit,media=media,recipes={p.name:sha(p) for p in sorted(own.glob('*.py'))},limits='Static review only. Surface crossing checks are not containment/all armor checks. Old body action retained as binding probe; new arm animation and equipped cape solve remain open. Cape hidden for review. No sprites, export, installation, game launch or desktop input.')
(own/'PROPOSED_REVIEW.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
rejected=dict(status='AUTHOR REJECTED R26 CARRY/WAIST',author_words="The arms aren't in the right position, the mid section bit is scrunched up and messed up",candidate=candidate['source'],sha256=candidate['source_sha256'],prior_receipt='art/lord/varangian_base/arm_reset_r26/PROPOSED_REVIEW.json',scope='Pose/waist rejected; preserve original-arm/source-neutral-wrist safeguards and earlier scoped approvals. Old native scene and Downloads/Lord_Original_Arms_R26 remain intact.',diagnosis='R26 attachment drift disproved. Rejected high/forward carry targets; waist pad/belt nearest-body weights introduced thigh response. Shared hidden collision mesh data identified and protected before rebinding.')
(own/'REJECTED_R26.json').write_text(json.dumps(rejected,indent=2),encoding='utf-8')
downloads=Path('C:/Users/danjo/Downloads/Lord_Carry_Waist_R27');downloads.mkdir(exist_ok=False)
for n,h in media['views'].items():
 src=root/'review_v4'/(n+'.png');assert sha(src)==h;dst=downloads/src.name;shutil.copyfile(src,dst);assert sha(dst)==h
shutil.copyfile(own/'PROPOSED_REVIEW.json',downloads/'REVIEW.json')
summary='R26 carry/waist REJECTED2026-10-10. R27 STATIC model PROPOSED: lower coupled two-hand carry with elbows bent/down/out, source-neutral wrists/frozen human fists/native bounds; original arm geometry/UV/skin retained. Waist pad/belt restored to donor lumbar binding after thigh-driven deformation; visible mesh made single-user so old collider weights remain intact. Saved twelve forearm/bracer versus chest/waist/neck surface checks clear, three deliberate unsafe edits rejected, nine body-follow/frame-return samples pass. All original body pose/actions/raw meshes/UV/material assignments and other weights preserved. Actual front/quarter/side/waist PNGs in Downloads/Lord_Carry_Waist_R27; exact native/checks in art/lord/varangian_base/carry_waist_r27/PROPOSED_REVIEW.json. Author pose/waist verdict pending; new arm motion/equipped cloth/export/install remain open.'
cloth_note='R27 corrects static arms/waist only; old cape replays remain hidden and preserved. No new cloth solve or all-action acceptance. Re-simulate with accepted equipped pose after author review; see carry_waist_r27/PROPOSED_REVIEW.json.'
data=read(repo/'PROJECT_WORK_ITEMS.json');lord=next(p for p in data['deliverables'] if p['id']=='U-LORD');rows=[]
raw=(repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8')
for ident,note in [('U-LORD-01',summary),('U-LORD-03',cloth_note)]:
 item=next(i for i in lord['items'] if i['id']==ident);start=raw.index('"id": "'+ident+'"');start=raw.index('          "evidence": ',start);end=raw.index('\n',start);old=raw[start:end];item['evidence']+=' '+note;new='          "evidence": '+json.dumps(item['evidence'],ensure_ascii=False)+','
 # HEAD may be compact JSON while the shared working copy is pretty-printed.
 # Own only the evidence key/value, not its surrounding whitespace/layout.
 rows.append(dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[old.lstrip(),new.lstrip()]]))
sys.path.insert(0,str(repo/'tools'));import project_work_items as wi
rendered=wi.render(data).decode() if isinstance(wi.render(data),bytes) else wi.render(data)
issue_lines=(repo/'ISSUES.md').read_text(encoding='utf-8').splitlines()
for ident in ['U-LORD-01','U-LORD-03']:
 old=next(x for x in issue_lines if x.startswith('| '+ident+' - '));new=next(x for x in rendered.splitlines() if x.startswith('| '+ident+' - '));rows.append(dict(path='ISSUES.md',after=None,text='',replace=[[old,new]]))
check=(repo/'art/lord/varangian_base/CHECKLIST.md').read_text(encoding='utf-8').splitlines();old=next(x for x in check if x.startswith('| 2 | Armed walk |'));new=old[:-1].rstrip()+'; R26 carry/waist rejected, [R27 corrected static carry and waist](carry_waist_r27/PROPOSED_REVIEW.json) PROPOSED, author model verdict pending. Original source arms/native bounds preserved; no new arm motion or cape solve |';rows.append(dict(path='art/lord/varangian_base/CHECKLIST.md',after=None,text='',replace=[[old,new]]))
claim=next(x for x in (repo/'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if x.startswith('- Sol 2026-10-10 CLAIM: Lord carrying pose and waist R27,'))
rows.append(dict(path='WORK_LOG.md',after=None,text=claim));rows.append(dict(path='WORK_LOG.md',after=None,text='- Sol 2026-10-10 RESULT: Lord R27 static carry/waist PROPOSED; '+summary,replace=[[claim,'~~'+claim+'~~']]))
whole=['art/lord/varangian_base/carry_waist_r27/'+n for n in ['inspect.py','compare_mount.py','build.py','audit.py','render.py','freeze.py','README.md','PROPOSED_REVIEW.json','REJECTED_R26.json']]
commit=root/'commit_v1';commit.mkdir(exist_ok=False);(commit/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2),encoding='utf-8');(commit/'message.txt').write_text('art(lord): correct carrying pose and waist binding\n\nR27 from acf28abd R26 source-arm reset. Preserve rejected native evidence.\nLower the equipped carry; restore single-user donor waist lumbar binding.\nOriginal source arms, native bounds, neutral wrists and fist preset retained.\nSaved equipped surface checks, body-follow/preservation and rejection gates pass.\nStatic model proposed only; author review, arm motion and cloth remain open.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print(json.dumps(dict(status=receipt['status'],candidate=receipt['candidate'],downloads=str(downloads),commit_spec=str(commit/'spec.json')),indent=2))
