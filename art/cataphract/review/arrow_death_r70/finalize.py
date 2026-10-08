"""Exact media binding; run only after inspecting decoded complete timelines."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));checks=json.loads((H/'saved_checks.json').read_text(encoding='utf-8'))
if (H/'media_receipt.json').exists():media=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'))
else:
 media={}
 for name in ['game','right','opposite']:media.update(json.loads((H/f'media_receipt_{name}.json').read_text(encoding='utf-8')))
 (H/'media_receipt.json').write_text(json.dumps(media,indent=2),encoding='utf-8')
assert sha(Path(rec['scene']))==rec['sha256']==checks['candidate_sha256'];assert sha(Path(rec['source']))==rec['source_sha256']
assert checks['protected_samples_per_scene']==385 and checks['arrow_samples']==769
assert set(media)=={'game','right','opposite'}
for name,d in media.items():assert sha(H/d['path'])==d['sha256'] and d['frames']==97 and d['duration_ms']==4850
close={n:{'path':n,'sha256':sha(H/n)} for n in ['horse_arrow_close.png','rider_blood_final_close.png']}
out={'status':'PROPOSED / author arrow-death review pending','reviewer':'Sol self-review, not independent or author acceptance','candidate_sha256':rec['sha256'],'reviewed':'All291 decoded GIF phases via12 timestamped native audit sheets, plus first arrow entry/final rider blood native close renders.','observations':['Horse arrow stays in the front armor throughout the approved fall, becoming visible above the fallen horse.','All approved original rider/horse/spear/garment motion is preserved.','Rider pool grows late and remains visible beneath the fallen rider through the complete final hold, including193.'],'checks':checks,'media':media,'close':close,'limitations':['One shown steel/darkerBlack/floral-round/lance assembly only.','Begins immediately after horse arrow impact; no flying projectile or new rider arrow.','Attachment follows actual front armor triangle; visual shell tracking, not a simulated arrow/armor penetration.','Original R68 filtered cloth/floor fitting retained, not a new physics solve.','No sprites, runtime/routing, installation or game acceptance.']}
(H/'visual_review.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('Bound final native/GIF/close evidence to exact R70 candidate.')
