"""Prepare a private-index commit for this round and exact owned ledger rows."""
import hashlib,json,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix()
def git(*args):return subprocess.check_output(['git','-C',str(R),*args])
def write(name,value):(O/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rejection=json.loads((O/'AUTHOR_REJECTION.json').read_bytes())
assert all(sha(R/p)==h for p,h in rejection['evidence'].items())
manifest=json.loads((O/'review_manifest.json').read_bytes());assert len(manifest['rows'])==3
entry={'status':'PROTOTYPE - strict contacts/settling fail, author review pending','active_source':False,'review':P+'/README.md','manifest':P+'/review_manifest.json','scope':'Closer rigid lance with butt socket on actual rear saddle cantle; forward0 I, maximum-right3 G and rear4 G source previews.','protected':'Original R147 actor/fist/horse/model/material/texture/action data unchanged; visible cape replaced explicitly by separate native contact copy.','remaining':'Band/cape/pole gear contacts, native cape settling, exact forward collider cache binding; other bank/moving clocks/variants/layers/export/runtime/install/live QA.','installed':False}
anchor='  "gravity_sling_r153": {'
insertion='  "saddle_secure_r154": '+json.dumps(entry,indent=2,ensure_ascii=True).replace('\n','\n  ')+',\n'+anchor
rows=[{'path':'art/border_rider/CURRENT_ART.json','text':'','replace':[[anchor,insertion],['"status": "PROTOTYPE - strict contact failure, source author review pending"','"status": "AUTHOR REJECTED - loose sling and lower support; frozen evidence retained"']]}]
board=json.loads(git('show','HEAD:PROJECT_WORK_ITEMS.json'))
def find(item):
 if isinstance(item,dict):
  if item.get('id')=='U-BOR-01':return item
  for child in item.values():
   got=find(child)
   if got:return got
 elif isinstance(item,list):
  for child in item:
   got=find(child)
   if got:return got
item=find(board);assert item
extra=' R154 saddle-secure PROTOTYPE (2026-10-11): Author rejects R153 loose support and requires butt on saddle, spear closer in. Exact R153 evidence frozen. Three separate protected R147 actor copies (forward0 I, measured max-right3 G, rear4 G) place full rigid2.76m lance in a compact rear-cantle leather socket with snug torso band. Cape copy uses native contact capture; original cape data retained with visibility replacement recorded. Complete three-camera4s source loops/close proofs,753 reopened whole/half/targeted-quarter checks and verified backups: '+P+'/review_manifest.json. Original209 mesh/hosts,80 materials/texture bindings,35 actions and9 evaluated poses per clip preserved. Saddle-anchor/rigidity numeric checks PASS; strict band/cape/pole gear contacts, native cloth settling and forward cached collider provenance remain FAIL/OPEN. Source author verdict and all other bank/independent gait/variant/layer/export/runtime/install/live QA OPEN. No game/desktop/runtime/sprite/install changes.'
old=json.dumps(item['evidence'],ensure_ascii=False)[1:-1];new=json.dumps(item['evidence']+extra,ensure_ascii=False)[1:-1]
rows.append({'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[old,new]]})
rows.append({'path':'art/border_rider/ANIMATION_CHECKLIST.md','after':None,'text':'\n### R154 saddle-supported carry — source preview, 2026-10-11\n\nAuthor rejected R153 loose mount. Forward0 I, max-right3 G and rear4 G copies\nnow seat the rigid lance butt at the actual rear cantle and bring the pole close\nto the back. Original actor/fist/body/material/action data preserved; separate\nnative cape copy visibility replacement explicit. Complete native multiview\ncycles and753 saved contact phases recorded in review/saddle_secure_r154/.\nAnchor/rigidity numeric pass; strict gear/cape contacts and loop settling fail.\nAuthor verdict and all other bank/moving clocks/variants/layers/export/game QA\nOPEN. No active-source promotion or install; U-BOR-01 remains OPEN.'})
rows.append({'path':'DESIGN.md','after':None,'text':'\n### Border Rider carried-lance saddle support — author correction 2026-10-11\n\nAuthor: “Too, loose. It\'s not secured. The butt of the spear should be on the\nsaddle.” Then: “Get it closer in”. This supersedes the old fixed lower tip\nbeside the right horse flank for the bow-state carry. R153 support is rejected;\noriginal shooting approvals retain their narrow scopes. R154 is a separate\nsource prototype with measured saddle socket and snug band, not an accepted\nphysics/export/installed solution. See art/border_rider/review/saddle_secure_r154/README.md.'})
claim='2026-10-11 Sol CLAIM R154 Border Rider secure saddle carry: owns art/border_rider/review/saddle_secure_r154/ and exact U-BOR-01/CURRENT/checklist evidence. Author rejects R153 loose sling; butt must rest on saddle, spear closer in. Preserve rejected evidence, R147 actor/horse/fists/cloth/materials/shooting clocks. Separate headless native preview only, no runtime/sprites/install/game/desktop.'
result='2026-10-11 Sol R154 RESULT, CLAIM RELEASED: Closer saddle-secure carry SOURCE PROTOTYPE for forward0 I, max-right3 G and rear4 G. Complete native multiview shooting loops;753 reopened samples preserve original actor/fist/horse/material/action data. Butt anchored at measured rear cantle; shaft rigidity numeric pass. Separate native cape copy documented; strict gear/cape contacts and settling fail, exact forward cached collider provenance incomplete. Author review and full bank/export/install/game QA OPEN, U-BOR-01 OPEN. Verified source backups and exact evidence: art/border_rider/review/saddle_secure_r154/review_manifest.json. No game/desktop/runtime/sprite/install changes.'
path=R/'WORK_LOG.md';data=path.read_bytes();assert data.count(claim.encode())==1;path.write_bytes(data.replace(claim.encode(),result.encode()))
rows.append({'path':'WORK_LOG.md','after':None,'text':result})
# Preflight every shared replacement in HEAD/index/worktree before rowcommit.
for row in rows:
 for old,new in row.get('replace',[]):
  for version,data in [('HEAD',git('show','HEAD:'+row['path'])),('index',git('show',':'+row['path'])),('worktree',(R/row['path']).read_bytes())]:
   assert data.replace(b'\r\n',b'\n').count(old.encode())==1,(row['path'],version,'nonunique row anchor')
whole=[p.relative_to(R).as_posix() for p in O.iterdir() if p.is_file() and (p.suffix in ('.py','.json','.md') or p.name in ('.gitattributes','.gitignore')) and p.name not in ('commit_spec.json','mirror_spec.json')]
for row in manifest['rows']:
 whole.extend([row['source'],row['native_cape_cache']])
 whole.extend(m['file'] for m in row['media'])
whole.append(P+'/_work/saddle_geometry.npz')
write('commit_spec.json',{'whole':sorted(set(whole)),'rows':rows})
(O/'commit_message.txt').write_text('art(border-rider): bring carried lance closer with saddle support\n\nR154, based on protected R147 actors and rejected R153 45897fec2b.\nAuthor: butt on saddle; get it closer in. Three native source previews,\n753 saved audit phases, original actor/material/action preservation and\nverified backups. Strict contact/cloth settling failures stay open.\nNo export, active-bank replacement, runtime, install, game or desktop.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print(json.dumps({'whole_files':len(set(whole)),'owned_row_files':len(rows),'rejected_evidence_unchanged':True,'preflight':True}))
