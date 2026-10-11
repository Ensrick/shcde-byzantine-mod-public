import json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];prior=R/'art/border_rider/review/flank_anchor_r151'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((prior/'review_manifest.json').read_bytes())
approval={'scope':'R151 shown stationary forward/rear carry only; refinement requested, not full-unit/game acceptance','author_words':'Good, for the strap holding the spear that sticks out from his back, can we make it more like a rifle strap that goes around his body and latches on to the spear at the bottom and top. Keep the spear more straight up and down, so the butt rests against the horses right flank, then show me these animations again.','prior_manifest':str((prior/'review_manifest.json').relative_to(R)).replace('\\','/'),'prior_manifest_sha256':sha(prior/'review_manifest.json'),'shown_media':[{ 'path':str(p.relative_to(R)).replace('\\','/'),'sha256':sha(p)} for p in [prior/'standing_aim_0_flank_anchor.gif',prior/'standing_aim_4_flank_anchor.gif']],'source_approval':'limited R151 source acceptance; new R152 geometry requires review','installed':False}
(O/'R151_LIMITED_APPROVAL.json').write_text(json.dumps(approval,indent=2)+'\n')
board=json.loads((R/'PROJECT_WORK_ITEMS.json').read_bytes());owned=[]
def visit(x):
 if isinstance(x,dict):
  if str(x.get('id','')).startswith('U-BOR'):owned.append(x)
  for v in x.values():visit(v)
 elif isinstance(x,list):
  for v in x:visit(v)
visit(board)
(O/'work_item_snapshot.json').write_text(json.dumps(owned,indent=2)+'\n')
current=json.loads((R/'art/border_rider/CURRENT_ART.json').read_text(encoding='latin1'))
print('R151 authority:',current.get('flank_anchor_r151'));print('Work items:',[(q['id'],q.get('status',q.get('name','parent'))) for q in owned])
spec={'whole':['art/border_rider/review/body_sling_r152/claim.py','art/border_rider/review/body_sling_r152/R151_LIMITED_APPROVAL.json','art/border_rider/review/body_sling_r152/work_item_snapshot.json'],'rows':[{'path':'WORK_LOG.md','after':None,'text':'2026-10-10 Sol CLAIM R152: author says Good to R151 stationary previews and requests two-point rifle-style sling around torso plus more upright lance, butt against horse RIGHT flank. Own art/border_rider/review/body_sling_r152 only; preserve R151 source/media and original actor/body/fists/materials/actions. Headless source review only, no sprites/runtime/install/game/desktop. Board U-BOR-01 remains OPEN; other art/runtime owners unaffected.'}]}
(O/'claim_spec.json').write_text(json.dumps(spec,indent=2)+'\n');(O/'claim_message.txt').write_text('art(border-rider): claim upright body sling refinement\n\nAgent: Sol\n')
