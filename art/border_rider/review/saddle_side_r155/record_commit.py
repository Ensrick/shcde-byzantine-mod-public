"""Prepare only R155 source files and exact owned coordination rows."""
import json,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix()
git=lambda *args:subprocess.check_output(['git','-C',str(R),*args])
m=json.loads((O/'review_manifest.json').read_bytes());a=json.loads((O/'saved_static_audit.json').read_bytes());assert a['R155_right_side_lower_shaft_test_pass'] and not a['R154_lower_shaft_baseline_pass']
entry={'status':'STATIC position preview - author verdict pending, full action not reviewed','active_source':False,'review':P+'/README.md','manifest':P+'/review_manifest.json','candidate':m['source'],'candidate_sha256':m['source_sha256'],'scope':'Extra lower shaft rests alongside anatomical RIGHT saddle side; original R147 actor/cape retained. No top socket/ties.','installed':False,'remaining':'Author static-position verdict; complete motion/contact/cloth/variant/facing/export/runtime/install/live QA.'}
anchor='  "saddle_secure_r154": {';insert='  "saddle_side_r155": '+json.dumps(entry,indent=2,ensure_ascii=True).replace('\n','\n  ')+',\n'+anchor
rows=[{'path':'art/border_rider/CURRENT_ART.json','text':'','replace':[[anchor,insert],['"status": "PROTOTYPE - strict contacts/settling fail, author review pending"','"status": "AUTHOR REJECTED - invented top socket; shaft must run down alongside right saddle side"']]}]
data=json.loads(git('show','HEAD:PROJECT_WORK_ITEMS.json'))
def find(v):
 if isinstance(v,dict):
  if v.get('id')=='U-BOR-01':return v
  for x in v.values():
   y=find(x)
   if y:return y
 elif isinstance(v,list):
  for x in v:
   y=find(x)
   if y:return y
item=find(data);assert item
extra=' R155 static saddle-SIDE correction (2026-10-11): Author REJECTS R154 invented top socket; extra shaft belongs down alongside saddle RIGHT side. R154 sources/media frozen. Separate R147-based frame691 source has full rigid lance along measured right saddle side, existing rifle-style sling/cuffs only, no socket/ties or original cape replacement. Eight native static images from four angles, reopened baseline RED/new local lower-extension test, original actor/fist/cape/geometry/hosts/material/action/evaluated pose preservation and verified source backup: '+P+'/review_manifest.json. This is STATIC POSITION ONLY; source author verdict and complete action/cloth/contact/variant/export/runtime/install/live QA OPEN. No game/desktop/runtime/sprite/install changes; prior scoped shooting approvals unchanged.'
rows.append({'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[json.dumps(item['evidence'],ensure_ascii=False)[1:-1],json.dumps(item['evidence']+extra,ensure_ascii=False)[1:-1]]]})
rows.append({'path':'DESIGN.md','after':None,'text':'\n### Border Rider lance rests alongside saddle RIGHT side — 2026-10-11\n\nAuthor rejects R154 top socket: “it\'s extra length is supposed to rest along\nthe right side of the saddle”. The shaft bearing is on the SIDE; its butt is\nlower down along the horse\'s right flank. No invented socket/ties/bracket.\nThis supersedes R154\'s top-butt interpretation. R155 is static position review\nonly, before motion changes: art/border_rider/review/saddle_side_r155/README.md.'})
rows.append({'path':'art/border_rider/ANIMATION_CHECKLIST.md','after':None,'text':'\n### R155 saddle SIDE placement — static review, 2026-10-11\n\nR154 top socket AUTHOR REJECTED. Extra lower shaft must extend down along\nanatomical RIGHT saddle side. R155 frame691 four-angle static source proof\nremoves invented mount; original R147 actor/cape/fists/materials/actions intact.\nReopened local position baseline RED/new placement numeric pass; complete\nanimation/cloth/contact/variant/export/game gates NOT reviewed. Source verdict\npending, no install. See review/saddle_side_r155/README.md; U-BOR-01 OPEN.'})
claim='2026-10-11 Sol CLAIM R155 Border Rider saddle SIDE correction: owns art/border_rider/review/saddle_side_r155 and exact U-BOR-01/current/design/checklist evidence. Author rejects R154 top socket; extra shaft must extend down alongside the RIGHT saddle side, close to rider. Freeze rejected source/media. Static position review before motion; original R147 actors/fists/cape/materials/actions protected. No new mount, physics, runtime/export/install/game/desktop.'
result='2026-10-11 Sol R155 RESULT, CLAIM RELEASED: STATIC POSITION ONLY, author review pending. R154 invented top socket rejected/frozen. Full canonical lance extends below measured RIGHT saddle-side bearing with existing sling/cuffs; no socket/ties/bracket, original R147 actor/fist/cape/material/geometry/action unchanged. Four-angle native full/close proofs; reopened local position baseline RED/new numeric pass, preservation/rigidity checks and SHA-verified backup. Exact checks/contact limits: art/border_rider/review/saddle_side_r155/review_manifest.json. Complete motion/physics/cloth/variant/export/install/game QA not claimed; U-BOR-01 OPEN. No game/desktop/runtime/sprite/install changes.'
p=R/'WORK_LOG.md';b=p.read_bytes();assert b.count(claim.encode())==1;p.write_bytes(b.replace(claim.encode(),result.encode()));rows.append({'path':'WORK_LOG.md','after':None,'text':result})
for row in rows:
 for old,new in row.get('replace',[]):
  for version,b in [('HEAD',git('show','HEAD:'+row['path'])),('index',git('show',':'+row['path'])),('worktree',(R/row['path']).read_bytes())]:assert b.replace(b'\r\n',b'\n').count(old.encode())==1,(row['path'],version)
whole=[p.relative_to(R).as_posix() for p in O.iterdir() if p.is_file() and p.name not in ('commit_spec.json','commit_message.txt')]
whole.append(m['source']);whole.extend((O/r['file']).relative_to(R).as_posix() for r in json.loads((O/'static_fitting_A.json').read_bytes())['native_renders'])
(O/'commit_spec.json').write_text(json.dumps({'whole':sorted(set(whole)),'rows':rows},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
(O/'commit_message.txt').write_text('art(border-rider): restore lance beside right saddle side\n\nR155 static position proof from protected R147; R154 f882debf rejected.\nAuthor: extra length rests along right saddle side, no invented mount.\nFour native angles, exact reopened baseline RED/local position pass and\noriginal actor/cape/fist/material/action preservation. Author verdict and\nall complete-action/export/install/game QA remain open.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print('R155 private-index spec prepared; exact own rows only.')
