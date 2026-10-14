"""Commit owned all-eight review and only exact additive shared ledger rows."""
import json,subprocess,re
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix()
git=lambda *args:subprocess.check_output(['git','-C',str(R),*args])
m=json.loads((O/'review_manifest.json').read_bytes());assert len(m['bank'])==8 and not m['installed'];assert all(b.get('numeric_carry_pass',True) for b in m['bank'])
def find(v):
    if isinstance(v,dict):
        if v.get('id')=='U-BOR-01':return v
        for q in v.values():
            hit=find(q)
            if hit:return hit
    elif isinstance(v,list):
        for q in v:
            hit=find(q)
            if hit:return hit
item=find(json.loads(git('show','HEAD:PROJECT_WORK_ITEMS.json')));assert item and item['status']=='open'
extra=' R160 complete all-eight stationary carry review (2026-10-13): author approves shown R159D far-right lance placement/sliding only: '+P+'/approval_R159.json. Exact approved forward R157C, far-right R159D and rear-left R158D source/media preserved. Five new carried-lance fittings retain original actors/horse/fists/UVs/materials/visibility/actions and nine evaluated poses;239 valid half keys and477 reopened quarter phases each, zero hard lance/rider/horse/bow crossings. Actual torso surface supplies turn indicator; approved local contact curves transfer to new fits only. Full Cycles4-second/40-frame all-eight front-quarter/full-horse and rear/close overview bank with sixteen decoded direction/view sheets inspected. Exact source/native/audit/media/private-backup bindings: '+P+'/review_manifest.json. Author verdict on five new fits and combined bank, recorded sling/cuff/cape/gear contacts and all other riding/clock/variant/layer/export/runtime/install/live gates OPEN. Geometric drape, not free physics. U-BOR-01 stays OPEN; Claude unit ownership retained. No active source or installation.'
rows=[{'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[json.dumps(item['evidence'],ensure_ascii=False)[1:-1],json.dumps(item['evidence']+extra,ensure_ascii=False)[1:-1]]]}]
entry={'status':m['status'],'active_source':False,'review':P+'/README.md','manifest':P+'/review_manifest.json','far_right_approval':P+'/approval_R159.json','sources':{b['id']:{'candidate':b['candidate'],'sha256':b['candidate_sha256'],'approved_lance_motion':b['approved_lance_motion']} for b in m['bank']},'installed':False,'remaining':'Author five-new-fit/all-eight verdict; recorded sling/cape/gear contacts; riding/clocks/variants/layers/joins/export/runtime/install/live QA.'}
anchor='  "far_right_clearance_r159": {'
rows.append({'path':'art/border_rider/CURRENT_ART.json','text':'','replace':[[anchor,'  "all_eight_back_slide_r160": '+json.dumps(entry,indent=2).replace('\n','\n  ')+',\n'+anchor]]})
rows.append({'path':'art/border_rider/APPROVALS.md','after':None,'text':'## 2026-10-13 - R159D far-right-shot lance back slide\n\nAuthor: "Good, let\'s keep that. Let\'s review all 8". Only the shown complete standing_aim_3 R159D carried-lance placement/sliding is 3D-approved. Exact committed source4079a68984, shown GIF and preview-manifest hashes: [approval receipt](review/all_eight_back_slide_r160/approval_R159.json). Approved forward R157C and rear-left R158D retained. Five new carries and combined all-eight review remain PROPOSED; recorded sling/cape/gear contacts and bank/export/install/live gates OPEN. Source/media unchanged; no active input or installation. Claude unit ownership retained.'})
rows.append({'path':'art/border_rider/ANIMATION_CHECKLIST.md','after':None,'text':'### R160 all-eight stationary carried-lance review - PROPOSED, 2026-10-13\n\nAuthor approves shown R159D far-right lance motion only. Preserve exact R157C forward/R159D far-right/R158D rear-left sources and pixels. Five new R147 actor copies share approved torso-local carry references; all original actor/horse/fist/UV/material/visibility/action records and nine evaluated actor poses retained.239 half-phase keys and477 reopened quarters per new direction, zero hard lance/rider/horse/bow crossings. Eight distinct relative aims, full4-second/40-frame Cycles front-quarter/full-horse and rear/close overviews, sixteen complete decoded direction/view sheets inspected. Exact bindings: review/all_eight_back_slide_r160/review_manifest.json. Five new source/combined bank verdicts, recorded sling/cape/gear contacts and all other riding/clocks/variants/layers/joins/export/runtime/install/live gates OPEN. Fitted geometry, not free physics; no installation. Claude remains general owner.'})
claim='2026-10-13 Sol CLAIM R160 ALL-EIGHT STANDING SHOT REVIEW: author approves shown R159D far-right lance motion and asks all8. Own new art/border_rider/review/all_eight_back_slide_r160 and exact approval/current/checklist/U-BOR-01/work-log rows. Preserve approved R157C forward/R159D far-right/R158D rear source and media; prepare remaining standing directions with original actors and shared approved carried-lance path. Claude general ownership retained. Native offline review only; no sprites/runtime/install/game/desktop changes.'
rows.extend([{'path':'WORK_LOG.md','after':None,'text':claim},{'path':'WORK_LOG.md','after':None,'text':'2026-10-13 Sol R160 RESULT, CLAIM RELEASED: exact author R159D carried-lance approval recorded; complete all-eight standing relative aims prepared for 3D review. Three approved sources/native pixels unchanged. Five new fits preserve original actors/horse/hands/materials/actions and nine evaluated poses;477 reopened quarter phases each zero hard lance/rider/horse/bow crossings. Three complete native40-frame/4-second overview GIFs and sixteen decoded direction/view sheets inspected; source/native/audit/media/private backup bindings in art/border_rider/review/all_eight_back_slide_r160/review_manifest.json. Clasp yaw not universal: actual torso surface used for transfer parameter, with full physical/pixel checks retained. Five new fits/combined bank author verdict, sling/cape/gear contacts and all other bank/live gates OPEN. Claude general ownership retained; no active source/sprites/runtime/install/game/desktop changes.'}])
whole=[]
for p in O.iterdir():
    if not p.is_file() or p.name.startswith('raw_') or p.name in ('commit_spec.json','commit_message.txt','mirror_spec.json','mirror_message.txt'):continue
    if p.suffix in ('.py','.md','.json','.txt'):assert not re.search(r'Users[\\/]+[A-Za-z]+[\\/]',p.read_text(errors='replace')),p.name
    whole.append(p.relative_to(R).as_posix())
for p in (O/'_work').iterdir():
    if p.is_file() and p.suffix in ('.blend','.npz','.npy'):whole.append(p.relative_to(R).as_posix())
for row in rows:
    for before,after in row.get('replace',[]):
        for label,data in [('HEAD',git('show','HEAD:'+row['path'])),('index',git('show',':'+row['path'])),('working',(R/row['path']).read_bytes())]:assert data.replace(b'\r\n',b'\n').count(before.encode())==1,(row['path'],label)
(O/'commit_spec.json').write_text(json.dumps({'whole':whole,'rows':rows},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
(O/'commit_message.txt').write_text('art(border-rider): prepare all eight standing carry reviews\n\nRecord author far-right approval, preserve three approved sources,\nfit five original actors using the approved back-slide references.\nComplete saved body/horse/bow guards, native all-eight motion review\nand verified private backup. New five/bank author verdict and gear\ncontacts remain open. No source promotion or installation.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print('Prepared',len(whole),'owned paths and exact shared rows.')
