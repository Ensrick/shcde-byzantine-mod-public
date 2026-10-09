import json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
m=read(H/'manifest.json')
m['remaining'][0]='LEFT selected distal skin/coat2 new face identities and138 sleeve/coat crossing pairs, plus RIGHT48 new identities and517 pairs, remain refused. No equipment acceptance.'
write(H/'manifest.json',m)
for name in ('README.md','FAILURE_REVIEW.md'):
    p=H/name;s=p.read_text()
    s=s.replace('LEFT coat selection clears;\nRIGHT selected sleeve/skin-coat intersections remain red.', 'LEFT has2 new selected skin identities and138 sleeve/coat pairs; RIGHT has48 and517.\nBoth selections remain red, even though the visible draft is improved.')
    s=s.replace('correct remaining RIGHT costume intersections','correct remaining LEFT and RIGHT costume intersections')
    p.write_text(s,encoding='utf-8')
p=ROOT/'art/hoplite/actions/DIG_CURRENT.json';d=read(p)
d['historical_r41_author_reset']['unapproved_reusable_body_source']=d.get('unapproved_reusable_body_source')
d['unapproved_reusable_body_source']=None
d['historical_r41_author_reset']['current_static_initial_pose_r36']=d.get('current_static_initial_pose_r36')
d['current_static_initial_pose_r36']=None
d['limitations']=m['remaining']
import hashlib
d['manifest']={'path':(H/'manifest.json').relative_to(ROOT).as_posix(),'sha256':hashlib.sha256((H/'manifest.json').read_bytes()).hexdigest(),'bytes':(H/'manifest.json').stat().st_size}
write(p,d)
print('Both costume selections recorded as refused; stale active body bank removed.')
