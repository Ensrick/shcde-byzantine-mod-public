"""Compact R122 raw contact samples without modifying native scenes."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[4];O=R/'art/border_rider/review/bow_case_r122'
for p in O.glob('*_contacts.json'):
 j=json.loads(p.read_text())
 if 'samples' not in j:continue
 samples=j.pop('samples');raw=O/'_work'/(j['id']+'_contact_samples.json')
 raw.write_text(json.dumps(samples,indent=2),encoding='utf-8')
 j['raw_samples']={'path':raw.relative_to(R).as_posix(),'sha256':hashlib.sha256(raw.read_bytes()).hexdigest()}
 j['frames_with_crossings']=sum(bool(s['crossing_triangle_pairs']) for s in samples)
 j['final_frame']=samples[-1]
 p.write_text(json.dumps(j,indent=2),encoding='utf-8')
print('R122 contact proofs compacted; native scenes unchanged')
