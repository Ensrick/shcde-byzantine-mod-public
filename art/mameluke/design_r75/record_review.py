"""Run only after opening the actual complete sheets and full critical frames."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);S=json.loads((H/'scene_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['scene_sha256']==M['scene_sha256'] and sha(M['gif'])==M['gif_sha256']
paths=[Path(p) for p in M['inspection_sheets']]
paths += [H/f'inspect_encoded_{i:02d}.png' for i in [0,16,31]]
paths += [O/'review'/v/f'p{f:03d}.png' for v,f in [('right',1),('right',17),('front',1),('game',1),('right',32)]]
paths += [O/'review'/'arm_uncovered.png',H/'before_after.jpg']
assert all(p.exists() for p in paths)
result={'reviewer':'Codex authoring agent; self-review, not independent','scene_sha256':S['scene_sha256'],'gif_sha256':M['gif_sha256'],'actual_opened_images':{str(p):sha(p) for p in paths},'coverage':'All32 native phases per3 fixed views inspected in6 contact sheets; full critical PNGs, uncovered shoulder-to-palm chain, same-stride before/after and decoded GIF start/middle/end. Image tools do not provide real-time playback.','observations':'Forward almost level lance, original unmodified fist and original right-arm constraints; rider stays seated, left shield remains visible and pole clears head/horse/hip kit in inspected phases. Native original horse/barding natural movement retained.','known_source_limitations':['Existing R51j rear curtain end/wrap seam retained; no claim of corrected cloth seam.','Representative ruddy/gold/plain-lance only; no appearance/pennon bank or game timing approval.'],'author_review':'pending','installed':False}
(H/'visual_review.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('Actual complete native self-review recorded; author verdict pending')
