"""Private-index commit: owned sources and exact additive evidence rows only."""
import json,subprocess,re
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix();old=R/'art/border_rider/review/soft_sling_shot_r156'
git=lambda *a:subprocess.check_output(['git','-C',str(R),*a])
m=json.loads((O/'review_manifest.json').read_bytes());a=json.loads((O/'saved_audit_C.json').read_bytes());assert m['numeric_carry_pass'] and a['sample_count']==477 and m['candidate_sha256']==a['source_sha256']
entry={'status':'Complete forward back-slide source preview - author verdict pending','active_source':False,'review':P+'/README.md','manifest':P+'/review_manifest.json','candidate':m['candidate'],'candidate_sha256':m['candidate_sha256'],'scope':'Torso-driven sliding back contact; fixed RIGHT saddle-side bearing, extra lower shaft pivots along right flank. Original actor/horse/fist/cape/material/action preserved.','installed':False,'remaining':'Author source verdict; recorded sling/cape/gear contacts; other aims/riding/independent clocks/variants/layers/export/runtime/install/live QA.'}
anchor='  "saddle_side_r155": {';insert='  "back_slide_r157": '+json.dumps(entry,indent=2).replace('\n','\n  ')+',\n'+anchor
rows=[{'path':'art/border_rider/CURRENT_ART.json','text':'','replace':[[anchor,insert],['"status": "STATIC position preview - author verdict pending, full action not reviewed"','"status": "3D-APPROVED shown static saddle-side position only; full action separate"']]}]
def find(v):
 if isinstance(v,dict):
  if v.get('id')=='U-BOR-01':return v
  for x in v.values():
   q=find(x)
   if q:return q
 elif isinstance(v,list):
  for x in v:
   q=find(x)
   if q:return q
item=find(json.loads(git('show','HEAD:PROJECT_WORK_ITEMS.json')));assert item
extra=' R157C isolated back-slide source preview (2026-10-13, latest direct author instruction; Claude general unit ownership retained): Author wants shaft to slide naturally along back, not robotically dodge elbow. R155 shown static position accepted narrowly; R156B failed body crossings/discrete branches preserved. R157A self-rejected337mm floating cape-driven fit. C uses2052 actual torso-weighted vertices, globally smooth back contact across turn and fixed RIGHT saddle-side bearing; extra lower shaft pivots along flank at original height. Source reset sentinel811 excluded;120 valid poses691..810,477 saved quarter phases have zero hard lance/rider/horse crossings, maximum axis step0.376 degrees and maximum nearest torso centerline distance40.9mm. Exact209 original mesh/hosts,80 materials,35 actions and9 original evaluated poses retained. Complete three-camera full/close40-frame native loops and decoded sheets reviewed; verified source backup. Source/media/audit bindings: '+P+'/review_manifest.json. All recorded sling/cloth/gear intersections remain OPEN, no free physical simulation claim. Author full-shot source verdict and other aims/riding/clocks/coats/shields/facings/layers/export/runtime/install/live QA pending; U-BOR-01 OPEN. No active input/runtime/sprite/install/game/desktop changes.'
rows.append({'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[json.dumps(item['evidence'],ensure_ascii=False)[1:-1],json.dumps(item['evidence']+extra,ensure_ascii=False)[1:-1]]]})
rows.append({'path':'DESIGN.md','after':None,'text':'\n### Border Rider natural back-slide source review — 2026-10-13\n\nLatest author direction: shaft should slide naturally along back, not move away from elbow robotically. R157C uses actual torso back contact and the RIGHT saddle-side support as a pivot, retaining original actors/actions. Extra lower shaft remains along right flank at original height; no invented mount. R156 robotic branch fit and R157A floating cape-driven support are failed history. Complete forward source preview only; all source/game acceptance and remaining fitting/variant/action coverage stay open. Claude general unit ownership retained. Evidence: art/border_rider/review/back_slide_r157/review_manifest.json.'})
rows.append({'path':'art/border_rider/ANIMATION_CHECKLIST.md','after':None,'text':'\n### R157C natural back slide — source review pending, 2026-10-13\n\nOne complete standing_aim_0 source, torso-only sliding contact, preserved RIGHT saddle-side bearing with lower shaft pivot.477 valid quarter phases: zero hard lance/body/horse crossings;0.376deg maximum quarter-step;40.9mm maximum nearest torso centerline gap. Three native full/close40-frame views and phase proof inspected, original209 mesh/hosts,80 materials,35 actions/poses preserved. Original reset sentinel after frame810 excluded. Cloth/sling/gear contacts remain explicit OPEN; source author verdict, other aims/riding/clocks/variants/layers/export/install/live QA pending. No installed change. Claude remains general unit owner. See review/back_slide_r157/README.md.'})
result='2026-10-13 Sol R157 RESULT, CLAIM RELEASED: latest narrowly authorized forward back-slide source preview C saved/reviewed/backed up; Claude general Border Rider ownership retained. Actual torso contact slides across back, RIGHT saddle-side bearing fixed and extra lower shaft pivots along flank. Original actor/horse/fists/cape/material/actions retained.477 valid quarter phases zero hard lance/body/horse crossings, axis step0.376deg, torso centerline gap40.9mm; all cloth/sling/gear contacts OPEN. Three native full/close complete40-frame views and decoded sheets inspected. R156 robotic source and R157A floating source preserved as failures. Exact evidence: art/border_rider/review/back_slide_r157/review_manifest.json. Author source verdict/other action/variant/clock/export/runtime/install/live QA pending; no game/desktop/runtime/sprite/install changes.'
rows.append({'path':'WORK_LOG.md','after':None,'text':result})
for row in rows:
 for before,after in row.get('replace',[]):
  for which,b in [('HEAD',git('show','HEAD:'+row['path'])),('index',git('show',':'+row['path'])),('worktree',(R/row['path']).read_bytes())]:assert b.replace(b'\r\n',b'\n').count(before.encode())==1,(row['path'],which)
excluded=set(json.loads((O/'PORTABLE_EVIDENCE.json').read_bytes())['raw_local_only']);whole=[];private=re.compile(r'Users[\\/]+[A-Za-z]+[\\/]')
for folder in (old,O):
 for p in folder.iterdir():
  if not p.is_file() or p.name in ('commit_spec.json','commit_message.txt','mirror_spec.json','mirror_message.txt') or p.relative_to(R).as_posix() in excluded:continue
  if p.suffix in ('.md','.py','.json','.txt'):assert not private.search(p.read_text(errors='replace')),(p.name,'personal path')
  whole.append(p.relative_to(R).as_posix())
 for p in (folder/'_work').iterdir():
  if p.is_file() and p.suffix in ('.blend','.npz'):whole.append(p.relative_to(R).as_posix())
(O/'commit_spec.json').write_text(json.dumps({'whole':sorted(set(whole)),'rows':rows},indent=2,ensure_ascii=False)+'\n',encoding='utf-8');(O/'commit_message.txt').write_text('art(border-rider): slide carried lance across anatomical back\n\nR157C complete forward source preview from protected R147, latest author\ndirection. Preserve right saddle-side support; remove elbow-selected jumps.\n477 valid quarter phases, native multiview recovery, original preservation\nand verified backup. Exclude reset sentinel from fitting. Failed sources\nretained; cloth/gear contacts, author verdict and bank/live QA stay open.\nNo runtime, sprite, installation or game/desktop changes.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8');print('Prepared',len(whole),'owned paths and five exact evidence rows.')
