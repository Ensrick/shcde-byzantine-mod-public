"""Run only after the primary agent opens all eight sheets at original detail."""
from pathlib import Path
import json,hashlib
H=Path(__file__).parent;m=json.loads((H/'media.json').read_text());rows=[]
for p in m['qa']:
 with Path(p).open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
 rows.append({'path':p,'sha256':sha})
record={'reviewed':True,'reviewer':'Sol self-review; not an independent review.','method':'Opened all eight contact sheets at original detail:160 chronological native frames in four full four-second aim6 loops, plus64 full-draw proof panels (two angles/all8 aims/four outfit-state combinations). Also inspected six pilot close views and three additional640px scale proofs individually. This is chronological frame inspection, not real-time playback.','opened_qa_sheets':rows,'finding':'Shield face is clear of sling. Upper cuff/end stay connected around shield rim. Source rider/horse/body/shield/lance appearance and motion retained in the inspected views.','limits':'New full visual chronology covers aim6 in four combinations. Other aims have sampled geometry/pose readbacks and new two-angle full-draw proofs; original R114 full motion review remains preserved. No claim of between-sample continuous collision or full garment contacts.','author_review':'pending','installed':False}
assert not (H/'SELF_REVIEW.json').exists();(H/'SELF_REVIEW.json').write_text(json.dumps(record,indent=2)+'\n');print('Actual self-review scope recorded.')
