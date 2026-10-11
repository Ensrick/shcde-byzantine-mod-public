import json,hashlib,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=R/'art/border_rider/review/gravity_sling_r153'
files=[old/'review_manifest.json']+list(old.glob('*_build_D.json'))+list(old.glob('*_gravity_sling.gif'))+list(old.glob('*_sling_close.jpg'))
rejected={'author_reports':["Too, loose. It's not secured. The butt of the spear should be on the saddle.","Get it closer in"], 'failed_source_commit':'45897fec2b','evidence':{p.relative_to(R).as_posix():sha(p) for p in files},'installed':False,'status':'AUTHOR REJECTED source-art support; original shooting approvals retained','scope':'R154 separate secured saddle-butt and close shoulder carry. R147 actors are immutable. No game/runtime/sprite changes.'}
(O/'AUTHOR_REJECTION.json').write_text(json.dumps(rejected,indent=2)+'\n',encoding='utf-8')
p=R/'WORK_LOG.md';line='2026-10-11 Sol CLAIM R154 Border Rider secure saddle carry: owns art/border_rider/review/saddle_secure_r154/ and exact U-BOR-01/CURRENT/checklist evidence. Author rejects R153 loose sling; butt must rest on saddle, spear closer in. Preserve rejected evidence, R147 actor/horse/fists/cloth/materials/shooting clocks. Separate headless native preview only, no runtime/sprites/install/game/desktop.'
if line.encode() not in p.read_bytes():
 with p.open('ab') as f:f.write(('\n'+line+'\n').encode())
board=json.loads((R/'PROJECT_WORK_ITEMS.json').read_bytes())
def walk(x):
 if isinstance(x,dict):
  if str(x.get('id','')).startswith('U-BOR'):print(json.dumps(x,ensure_ascii=False))
  for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
walk(board)
