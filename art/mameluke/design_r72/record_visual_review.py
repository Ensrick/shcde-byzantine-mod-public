"""Record authoring-agent inspection of the actual completed native media."""
from pathlib import Path
import json,hashlib
from PIL import Image
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
S=json.loads((H/'scene_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text());F=json.loads((H/'framing_checks.json').read_text())
assert M['scene_sha256']==F['scene_sha256']==S['sha256'] and not F['failed_samples']
assert sha(S['scene'])==S['sha256'] and sha(M['gif'])==M['gif_sha256']
assert len(M['inspection_sheets'])==15
poster=H/'gif_inspection_frame.png'
with Image.open(M['gif']) as im:
 im.seek(22);im.convert('RGB').save(poster)
V={'reviewer':'Sol, authoring agent self-review; not independent review','date':'2026-10-09','scene_sha256':S['sha256'],'gif_sha256':M['gif_sha256'],
 'self_review_status':'ready for author native review','inspection_sheets':{p:sha(p) for p in M['inspection_sheets']},
 'method':'Inspected all15 replacement phase sheets (97 fall phases in each of3 fixed views), plus selected full-size native PNGs. All351 PNG inputs pass boundary-alpha gate. GIF decoded frame inspected separately; full real-time playback was not observed by agent.',
 'observations':['Original rider/horse fall and source shield release are preserved; lance is equipped at start, then separates and lies on the floor; saber remains stowed.','Standing hand/fist and protected armor/trim/cloth details preserved; bounded rigid hip-kit correction shows no obvious independent detachment in phase review.','Full weapon retained in replacement views; initial clipped previews are negative evidence only.','Side projection makes the fallen rider look more upright; opposite/game views show the approved lying fall. Do not reauthor an approved body based on one projection alone.'],
 'limits':['Native plain-lance ruddy/gold loadout only; source shield still has its approved settling roll.','Numerical geometry/guard checks do not establish continuous clearance, general self-collision or natural motion.','No author verdict on R72 yet, no other loadout/palette review, no sprite export, runtime changes or game acceptance.'],
 'author_review':'pending','installed':False}
(H/'visual_review.json').write_text(json.dumps(V,indent=2),encoding='utf-8')
print('Actual native review recorded; author verdict pending')
