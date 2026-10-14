"""Commit owned files and exact additive rows; retain concurrent staged work."""
import json,re,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix()
git=lambda *args:subprocess.check_output(['git','-C',str(R),*args])
manifest=json.loads((O/'review_manifest.json').read_bytes());assert manifest['numeric_carry_pass'] and not manifest['installed']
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
extra=' R159D greater far-right lance clearance PROPOSED (2026-10-13, direct author correction): one continuous turn-driven slide increased0.15 to0.34m rearward with0.38m lateral travel at upper guide reference, fixed RIGHT saddle-side bearing. Original208 mesh/hosts,78 materials,34 actions and9 evaluated actor poses preserved. Baseline RED25 Upper outfit crossings reproduced; trial A rejected40 and C rejected4 actual equipped bow crossings; corrected saved477 quarter phases have zero hard lance/rider/horse/bow crossings. Complete three-camera full/close40-frame native loops inspected. Exact source/audit/media/backup bindings: '+P+'/review_manifest.json. Author also approves shown rear-left R158D carried-lance placement/sliding only: '+P+'/rear_left_approval.json. Approved R157C forward and R158D rear sources/media unchanged. New far-right author verdict, recorded sling/cape/gear contacts and all other bank/export/runtime/install/live gates OPEN. No active source or installation; Claude unit ownership retained; U-BOR-01 stays OPEN.'
rows=[{'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[json.dumps(item['evidence'],ensure_ascii=False)[1:-1],json.dumps(item['evidence']+extra,ensure_ascii=False)[1:-1]]]}]
entry={'status':manifest['status'],'active_source':False,'review':P+'/README.md','manifest':P+'/review_manifest.json','candidate':manifest['candidate'],'candidate_sha256':manifest['candidate_sha256'],'rear_left_approval':P+'/rear_left_approval.json','scope':manifest['scope'],'installed':False,'remaining':'Author far-right verdict; recorded sling/cape/gear contacts; other aims/riding/clocks/variants/layers/joins/export/runtime/install/live QA.'}
anchor='  "directional_back_slide_r158": {'
rows.append({'path':'art/border_rider/CURRENT_ART.json','text':'','replace':[[anchor,'  "far_right_clearance_r159": '+json.dumps(entry,indent=2).replace('\n','\n  ')+',\n'+anchor]]})
rows.append({'path':'art/border_rider/APPROVALS.md','after':None,'text':'## 2026-10-13 - R158D rear-left-shot lance back slide\n\nAuthor: "It\'s looking good on the rear shot from the left". Only the shown complete stationary standing_aim_4 carried-lance placement and sliding motion is 3D-approved. Exact source commit042717e5b9, scene/GIF hashes and full author quote: [approval receipt](review/far_right_clearance_r159/rear_left_approval.json). Far-right correction remains separate. Recorded sling/cape/gear contacts, all other aims/riding/clocks/variants/export/install/live QA remain OPEN. Source/media unchanged; no active input or installation. Claude ownership retained.'})
rows.append({'path':'art/border_rider/ANIMATION_CHECKLIST.md','after':None,'text':'### R159D greater far-right clearance - PROPOSED, 2026-10-13\n\nAuthor asks more lance clearance on standing_aim_3; one coherent turn-driven slide increased0.15 to0.34m rearward plus0.38m lateral upper-guide travel, original rider/hands/horse/material/actions retained. Baseline RED25 hard crossings; trial A self-rejected40 and C4 equipped bow crossings. New complete saved ten-part hard guard includes bow:477 quarter phases zero hard lance/rider/horse/bow crossings. Complete native three-camera full/close40-frame loops inspected. Source/audit/media/backup: review/far_right_clearance_r159/review_manifest.json. Original forward R157C approval and shown rear-left R158D narrow approval preserved. New far-right visual verdict and recorded sling/cape/gear contacts remain OPEN; no free native physics claim or other bank/export/install/live acceptance. No installation.'})
claim='2026-10-13 Sol CLAIM R159 FAR-RIGHT LANCE CLEARANCE: author asks greater lance clearance during rear far-right standing_aim_3 and approves shown rear-left R158D motion. Own new art/border_rider/review/far_right_clearance_r159 plus exact dated approval/current/checklist/U-BOR-01/work-log rows. Preserve frozen R157C forward, R158D rear, original rider/hands/horse/materials/actions; correct one continuous far-right sling trajectory. Claude general ownership retained; no sprites/runtime/install/game/desktop changes.'
rows.extend([{'path':'WORK_LOG.md','after':None,'text':claim},{'path':'WORK_LOG.md','after':None,'text':'2026-10-13 Sol R159 RESULT, CLAIM RELEASED: greater far-right lance clearance D PROPOSED. Baseline RED25 Upper outfit crossings reproduced; A self-rejected40 and C self-rejected4 actual bow crossings. Fixed right saddle-side bearing with one continuous larger rearward/lateral turn-driven slide gives zero hard lance/rider/horse/bow crossings in477 saved quarter phases. Original208 mesh/hosts,78 materials,34 actions and9 evaluated actor poses preserved; complete native three-camera full/close40-frame loops inspected and private source/raw receipt backup verified. Exact bindings: art/border_rider/review/far_right_clearance_r159/review_manifest.json. Recorded author rear-left R158D narrow motion approval; frozen R157C/R158D sources/media unchanged. New far-right author verdict, sling/cape/gear contacts and all other bank/export/runtime/install/live gates OPEN. Claude general ownership retained. No active source/sprite/runtime/install/game/desktop changes.'}])
whole=[];excluded={'build_A.json','build_C.json','build_D.json','commit_spec.json','commit_message.txt','mirror_spec.json','mirror_message.txt'}
for p in O.iterdir():
    if not p.is_file() or p.name in excluded:continue
    if p.suffix in ('.py','.md','.json','.txt'):assert not re.search(r'Users[\\/]+[A-Za-z]+[\\/]',p.read_text(errors='replace')),p.name
    whole.append(p.relative_to(R).as_posix())
for p in (O/'_work').iterdir():
    if p.is_file() and p.suffix in ('.blend','.npz'):whole.append(p.relative_to(R).as_posix())
for row in rows:
    for before,after in row.get('replace',[]):
        for label,data in [('HEAD',git('show','HEAD:'+row['path'])),('index',git('show',':'+row['path'])),('working',(R/row['path']).read_bytes())]:assert data.replace(b'\r\n',b'\n').count(before.encode())==1,(row['path'],label)
(O/'commit_spec.json').write_text(json.dumps({'whole':whole,'rows':rows},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
(O/'commit_message.txt').write_text('art(border-rider): increase far-right lance clearance\n\nPreserve complete original actor and approved forward/rear clips.\nReproduce25 baseline crossings; larger coherent turn slide clears\n477 saved quarter phases. Native multi-angle complete-motion review\nand verified backup; new visual verdict and gear contacts pending.\nRecord author rear-left motion approval. No install or promotion.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print('Prepared',len(whole),'owned paths and exact shared rows.')
