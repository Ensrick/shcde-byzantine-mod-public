"""Freeze this author's narrow standing approval and the next moving source."""
import hashlib,json,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent; R=O.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prior=R/'art/border_rider/review/all_eight_back_slide_r160'
m=json.loads((prior/'review_manifest.json').read_bytes())
for row in m['bank']:
    assert sha(R/row['candidate'])==row['candidate_sha256']
media=[]
for name in ('eight_close_front_quarter.gif','eight_close_rear.gif','eight_full_front_quarter.gif'):
    p=prior/name; item={'file':p.relative_to(R).as_posix(),'sha256':sha(p)}; assert next(a['sha256'] for a in m['media'] if a['file']==item['file'])==item['sha256']; media.append(item)
approval={'date':'2026-10-14','author_words':"That'll do. Let's continue working on animations.",'scope':'Shown all-eight stationary relative-shot carried-lance placement/sliding only. Preserve the eight exact source actions and shown pixels. Not approval of full gear contacts, moving shots, independent clocks, variants, export, installation or gameplay.','source_commit':'506247f6c3','preview_manifest':(prior/'review_manifest.json').relative_to(R).as_posix(),'preview_manifest_sha256':sha(prior/'review_manifest.json'),'sources':[{k:a[k] for k in ('id','candidate','candidate_sha256')} for a in m['bank']],'media':media,'active_source':False,'installed':False}
dest=prior/'approval.json'
if dest.exists():assert json.loads(dest.read_bytes())==approval
else:dest.write_text(json.dumps(approval,indent=2)+'\n')
row=next(x for x in json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes())['actions'] if x['id']=='moving_aim_0')
assert sha(R/row['candidate'])==row['candidate_sha256']
case={'request':'Get started on the next animation','scope':'Complete moving-forward shot with approved natural lance carry adapted to actual moving saddle and torso. Original shot, horse, hands, shield, cape, bow/case, UVs/materials/actions protected. One action for author review; independent upper/horse clocks remain a later integration gate.','source':row['candidate'],'source_sha256':row['candidate_sha256'],'approved_reference':m['bank'][0]['candidate'],'approved_reference_sha256':m['bank'][0]['candidate_sha256'],'approved_bank':(prior/'approval.json').relative_to(R).as_posix(),'approved_bank_sha256':sha(dest),'valid_frame_range':[691,810],'fps':30,'author_review':'pending','installed':False}
(O/'_work').mkdir(exist_ok=True); (O/'case.json').write_text(json.dumps(case,indent=2)+'\n')
print('Frozen moving-forward source and exact all-eight standing approval.')
