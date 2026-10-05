"""Record author acceptance of R89 static pose, not the complete walk."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
m=read(HERE/'manifest.json')
assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
status='Author accepted R89 static elbow-down shield pose. Apply it to the complete R87 walk and recheck/review the loop; no full animation approval or installation.'
m.update(author_review='accepted_static_pose_only',status=status,author_evidence='User: Excellent. What other animations do we need?');write(HERE/'manifest.json',m)
p=HERE.parent/'CURRENT_REVIEW.json';d=read(p);d['sword_walk_review_r89'].update(status=status,author_review='accepted_static_pose_only');write(p,d)
p=REPO/'art/reference_workflow/cases/vanguard-walk-r89/case.json';d=read(p);d['author_review'].update(status='accepted_static_pose_only',evidence=m['author_evidence']);write(p,d)
print('R89 static pose acceptance recorded; complete walk still pending.')
