"""Record the author's exact verdict against the reviewed saved scene."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent
m=json.loads((HERE/'manifest.json').read_text());assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
approval={'state':'3D-APPROVED','date':'2026-10-07','author_quote':'Ok, good, fixed it then. Next?','scene':m['scene'],'sha256':m['sha256'],'review_commit':'37885bc8','scope':'Corrected spare grip and displayed equipped relaxed idle. Original fingers, wrist and shield arm preserved. Reuse corrected grip on other approved actions with complete saved and visual rechecks; no export/install.'}
(HERE/'approval.json').write_text(json.dumps(approval,indent=2)+'\n');m.update(status='3D-APPROVED corrected spare grip/equipped relaxed idle; author 2026-10-07: Ok, good, fixed it then. Next?; no export/install.',approval='approval.json');(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
media=json.loads((HERE/'media_review.json').read_text());media.update(state='3D-APPROVED',author_review=approval);(HERE/'media_review.json').write_text(json.dumps(media,indent=2)+'\n')
p=AR/'CURRENT_REVIEW.json';current=json.loads(p.read_text());current['javelin_relaxed_idle_r105'].update(status=m['status'],author_review='accepted_corrected_grip_and_relaxed_idle',approval='javelin_palm_r105/approval.json',author_quote=approval['author_quote']);p.write_text(json.dumps(current,indent=2)+'\n')
