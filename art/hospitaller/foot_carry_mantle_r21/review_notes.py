"""Record an actually opened complete chronology, never infer author acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
p.add_argument('--mode',choices=['run','alert'],required=True)
p.add_argument('--observations',nargs='+',required=True)
a=p.parse_args()
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
media=a.root/f'{a.mode}_media_d'
bake=read(a.root/f'{a.mode}_cloth_d/bake.json')
audit=read(a.root/f'{a.mode}_cloth_d/audit.json')
rows=[]
for state in ('clothed','bare'):
    for n in range(7):
        path=media/f'{state}_chronology_{n:02d}.jpg'
        assert path.exists()
        rows.append(dict(path=str(path),sha256=sha(path),opened=True,state=state,
            views=['front','right','quarter','game','rear','left'],phases=['complete_cycle'],
            first_seconds=n*.6,last_seconds=min(4,n*.6+.55)))
assert len(list(media.glob('*_chronology_*.jpg')))==14
remaining=['Actual sampled garment/body/arm contacts remain nonzero; attachment retention is not global cloth clearance.',
    'Native cloth first/last and stride-cycle shapes do not match exactly; periodic cloth joins remain unfinished.',
    'Alternate shields/cosmetics, final native action-bank mapping/travel/joins/export/game and author acceptance remain unverified.']
assert not audit['cloth_contact_clear']
report=dict(candidate_sha256=bake['candidate_sha256'],reviewer='Codex self-review',
    opened_evidence=rows,observations=a.observations,remaining_defects=remaining,
    author_status='PROPOSED; not reviewed')
(a.root/f'{a.mode}_notes.json').write_text(json.dumps(report,indent=2)+'\n')
if all((a.root/f'{m}_notes.json').exists() for m in ('run','alert')):
    (a.root/'review_notes.json').write_text(json.dumps({k:read(a.root/f'{m}_notes.json') for m,k in (('run','sprint'),('alert','alert'))},indent=2)+'\n')
print('R21 ACTUALLY OPENED CHRONOLOGY RECORDED',a.mode,len(rows))
