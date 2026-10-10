"""Actual authoring-agent review recorded after opening all named images."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'));S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
files=M['inspection_sheets']+[str(H/(Path(x['file']).stem+f'_frame{i:02d}.png')) for x in M['outputs'] for i in [0,36,71]]+[str(Path(I['output'])/'diagnostic'/('arms_'+v+'.png')) for v in ['front','right']]
assert len(files)==17 and all(Path(p).exists() for p in files)
assert sha(S['scene'])==S['scene_sha256']
record={'actually_inspected':True,'reviewer':'Sol, authoring-agent self-review; not independent','candidate_scene_sha256':S['scene_sha256'],'inspected':files,'observations':'Opened all9 complete72-phase native timeline sheets (game/right/front), decoded start/middle/end of both GIFs, and800px unobstructed front/side arm renders. Also opened original native game/front/side probe and first/middle PNGs. Upright head/body posture and raised shield match approved R77 posture intent; saber is more upright than relaxed source and stays in original fist. Whole shoulder/elbow/hand chain looks intact in unobstructed images; no apparent stretched arm or detached rider. Horse/seat/cloth/tack subtle loop preserved, complete body/weapon fit framing. Adjacent timeline phases and loop endpoints show no apparent snap. Production material/textile details remain consistent with approved source. This is visual image/timeline inspection, not real-time native playback or proof of continuous collisions/clinical anatomy.','author_review':'pending','installed':False}
assert not (H/'inspection_notes.json').exists();(H/'inspection_notes.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
failure=json.loads((H/'media_failure.json').read_text(encoding='utf-8'))
assert failure['bytes']>=5_000_000
for row in M['outputs']:assert row['frames']==72 and row['duration_ms']==3600 and row['bytes']<5_000_000 and sha(row['file'])==row['sha256']
with (H/'INCIDENT.md').open('a',encoding='utf-8') as f:f.write('\nGREEN: final960x340 primary GIF4,574,299bytes and original-size1080x570\ncomparison3,267,804bytes, both72frames/3600ms. Native scene SHA unchanged;\ncompose verifies hashes of all216 original PNGs and exact approved comparison\nPNG source. All17 named review images actually opened. Exact evidence in\nmedia_receipt.json and inspection_notes.json. Authoring-agent self-review only;\nauthor native verdict pending, no game installation.\n')
print('Actual17-image visual inspection and corrected media size/timing recorded.')
