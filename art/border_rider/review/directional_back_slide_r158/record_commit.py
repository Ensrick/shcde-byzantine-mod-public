"""Commit isolated sources plus exact additive shared evidence rows."""
import json,re,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix()
git=lambda *a:subprocess.check_output(['git','-C',str(R),*a])
manifest=json.loads((O/'review_manifest.json').read_bytes())
assert manifest['actions'][1]['numeric_carry_pass'] and not manifest['actions'][0]['numeric_carry_pass'] and not manifest['installed']
entry={'status':manifest['status'],'active_source':False,'review':P+'/README.md','manifest':P+'/review_manifest.json','sources':{a['id']:{'candidate':a['candidate'],'sha256':a['candidate_sha256']} for a in manifest['actions']},'scope':'Two complete stationary motion previews only; far-right FIT-FAILED, rear sampled hard-guard pass; original actors and approved forward retained.','installed':False,'remaining':'Far-right sleeve crossings/excessive separation; author verdict; sling/cape/gear contacts; other aims/riding/clocks/variants/layers/export/runtime/install/live QA.'}
anchor='  "back_slide_r157": {'
insert='  "directional_back_slide_r158": '+json.dumps(entry,indent=2).replace('\n','\n  ')+',\n'+anchor
rows=[{'path':'art/border_rider/CURRENT_ART.json','text':'','replace':[[anchor,insert]]}]
def find(v):
 if isinstance(v,dict):
  if v.get('id')=='U-BOR-01':return v
  for q in v.values():
   r=find(q)
   if r:return r
 elif isinstance(v,list):
  for q in v:
   r=find(q)
   if r:return r
item=find(json.loads(git('show','HEAD:PROJECT_WORK_ITEMS.json')));assert item and item['status']=='open'
extra=' R158 complete far-right/rear motion previews (2026-10-13, latest direct author request; Claude ownership retained). Rear D passes sampled lance/body/horse checks. Far-right J remains FIT-FAILED:25 quarter-phase Upper outfit crossings, maximum measured torso separation194.7mm; no source/export promotion. Its smooth turn motion is shown only as a diagnostic. Approved R157C forward untouched. Each direction retains208 mesh/hosts,78 materials,34 actions and9 evaluated actor poses.477 saved quarter samples each; native three-camera full/close40-frame loops and exact source/audit/media/backup bindings: '+P+'/review_manifest.json. Failed sources/probes retained. Far-right fit, sling/cape/gear contacts, author verdict and all remaining bank/live gates stay OPEN. No active input/runtime/sprite/install/game/desktop changes; U-BOR-01 stays OPEN.'
rows.append({'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[json.dumps(item['evidence'],ensure_ascii=False)[1:-1],json.dumps(item['evidence']+extra,ensure_ascii=False)[1:-1]]]})
rows.append({'path':'art/border_rider/ANIMATION_CHECKLIST.md','after':None,'text':'### R158 far-right/rear motion review - far-right fit FAILED, 2026-10-13\n\nComplete standing_aim_3 J and standing_aim_4 D native loops;477 saved quarter phases each. Rear D has zero sampled hard crossings. Far-right J has25 Upper outfit crossings and194.7mm maximum torso separation; source/export gate remains FAILED, motion preview only. Original actors/materials/actions and approved R157C forward retained. Bindings: review/directional_back_slide_r158/review_manifest.json. Sling/cape/gear contacts, author verdict and all bank/install/live gates stay OPEN. No source promotion or installation. Claude remains general unit owner.'})
claim='2026-10-13 Sol CLAIM R158 DIRECTIONAL LANCE SOURCE PREVIEWS: latest author request far-right and rear shots, naturally sliding back contact from approved R157C; own new art/border_rider/review/directional_back_slide_r158 plus exact checklist/current/U-BOR-01/work-log rows only. Preserve approved R157C and original directional riders/hands/horses/materials/actions. Claude general ownership unchanged; no bank/runtime/install/game/desktop changes.'
rows.append({'path':'WORK_LOG.md','after':None,'text':claim})
rows.append({'path':'WORK_LOG.md','after':None,'text':'2026-10-13 Sol R158 RESULT, CLAIM RELEASED: complete far-right J/rear D motion previews saved/reviewed/backed up. Rear D sampled hard-guard PASS; far-right J FIT-FAILED with25 Upper outfit quarter-phase crossings and194.7mm maximum torso separation. Diagnostic review only; no promotion or waiver. Original208 mesh/hosts,78 materials,34 actions and9 evaluated actor poses retained per clip; approved R157C forward untouched.477 saved samples each, complete native full/close views inspected; hashes/scope in art/border_rider/review/directional_back_slide_r158/review_manifest.json. Far-right fitting, sling/cape/gear contacts, author verdict and remaining bank/live QA stay OPEN. Failed history retained. Claude ownership unchanged. No active source/runtime/sprite/install/game/desktop change.'})
private=re.compile(r'Users[\\/]+[A-Za-z]+[\\/]');excluded=set(json.loads((O/'PORTABLE_EVIDENCE.json').read_bytes())['raw_local_only'])
whole=[]
for p in O.iterdir():
 if not p.is_file() or p.name in excluded or p.name in ('commit_spec.json','commit_message.txt','mirror_spec.json','mirror_message.txt'):continue
 if p.suffix in ('.md','.py','.json','.txt'):assert not private.search(p.read_text(errors='replace')),p.name
 whole.append(p.relative_to(R).as_posix())
for p in (O/'_work').iterdir():
 if p.is_file() and p.suffix in ('.blend','.npz'):whole.append(p.relative_to(R).as_posix())
for row in rows:
 for before,after in row.get('replace',[]):
  for label,data in [('HEAD',git('show','HEAD:'+row['path'])),('index',git('show',':'+row['path'])),('working tree',(R/row['path']).read_bytes())]:assert data.replace(b'\r\n',b'\n').count(before.encode())==1,(row['path'],label)
(O/'commit_spec.json').write_text(json.dumps({'whole':whole,'rows':rows},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
(O/'commit_message.txt').write_text('art(border-rider): record directional lance motion previews\n\nR158 from approved forward3b4d82fc and frozen R147 directions.\nRear D passes sampled hard guards; far-right J remains FIT-FAILED\nwith25 garment crossings and194.7mm maximum torso separation.\nComplete native diagnostic loops, original actor preservation and\nverified backup. Failure and all bank/live gates remain open.\nClaude general ownership retained. No source promotion/install.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print('Prepared',len(whole),'owned paths and exact shared evidence rows.')
