"""Hash a completed motion view while the unchanged render job finishes others."""
import argparse
import hashlib
import json
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--raw',type=Path,required=True)
p.add_argument('--settings',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--view',default='front_left')
a=p.parse_args()
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
r=json.loads(a.settings.read_text())
assert r['candidate_sha256']==sha(a.candidate)
assert r['production'] and not r.get('unobstructed')
frames=[*range(1,145,2),144]
images=[]
for stage in ('neutral','mask'):
    for frame in frames:
        path=a.raw/f'{stage}_{a.view}_{frame:03d}.png'
        assert path.exists(),f'Motion view not complete: {path.name}'
        images.append(dict(name=path.name,sha256=sha(path)))
r.update(frames=frames,views=[a.view],images=images,
    early_complete_view=True,settings_receipt_sha256=sha(a.settings),
    provenance='Completed view from the still-running unchanged renderer; settings matched to the same candidate proof job')
a.out.write_text(json.dumps(r,indent=2))
print(json.dumps(dict(candidate_sha256=r['candidate_sha256'],frames=len(frames),views=r['views'])))
