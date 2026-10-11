"""Record actual single-agent visual review after all files have been opened."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text());R=json.loads((H/'render_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text())
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(S['scene'])==S['scene_sha256']==R['scene_sha256']==M['scene_sha256']
for row in R['rows']+M['outputs']:assert sha(row['file'])==row['sha256']
deps=[H/'fit.py',H/'build.py',H/'render.py',H.parent/'design_r88/guard.py',H.parent/'design_r89/palettes.py',H.parent/'design_r74/idle.py',Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/tools/gear_kit.py')]
out=dict(scene_sha256=S['scene_sha256'],source_sha256=S['source_sha256'],reviewer='Sol single-agent self-review, not independent',date='2026-10-10',all_original_anatomy_and_five_trial_views_opened=True,source_selection_proof_opened=True,all_final_frames_and_compositions_opened=True,observations=['Both saved native true sides show caps seated higher against the unchanged neck/head; upper coat follows rather than isolated collar raising.','Matched original/pre-fit/fitted quarter comparison keeps the same head/pose; no new shoulder-scale distortion apparent in shown static views.','Original worn scale textures and finishing retained, lower outfit/horse unchanged.','Inherited dark underarm/rear sleeve interfaces remain visible; these and elevated shoulder clearance still require complete-action review.'],checks=S['checks'],coverage='Static representative ruddy/gold equipped pose, original-vs-scale actual anatomy, five native in-memory views, four fresh saved native views and four compositions. 61 active-idle integer-phase finite/topology checks only; no all-action contact certificate.',dependency_sha256={str(p):sha(p) for p in deps},author_review='pending',installed=False)
(H/'review_receipt.json').write_text(json.dumps(out,indent=2))
