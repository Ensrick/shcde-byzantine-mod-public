"""Freeze rejected R154 and claim a static placement correction only."""
import hashlib,json
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=R/'art/border_rider/review/saddle_secure_r154';manifest=json.loads((old/'review_manifest.json').read_bytes())
evidence={str((old/'review_manifest.json').relative_to(R)):sha(old/'review_manifest.json')}
for row in manifest['rows']:
 assert sha(R/row['source'])==row['source_sha256']
 evidence[row['source']]=row['source_sha256']
 for media in row['media']:
  assert sha(R/media['file'])==media['sha256'];evidence[media['file']]=media['sha256']
(O/'AUTHOR_REJECTION.json').write_text(json.dumps({'failed_source_commit':'f882debf','reports':["You messed up the spear, it's not resting on the right side of the saddle, it's extra length is supposed to rest along the right side of the saddle instead of this weird nonsensical contraption you've made.", 'Really try to follow instructions instead of inventing nonsense.'],'evidence':evidence,'installed':False,'cause':'Misread on-the-saddle as butt-on-top; invented socket/ties instead of shaft resting alongside the anatomical right saddle side.','correction_scope':'Static placement first. Original R147 model/actors/cape/fists/materials/shooting untouched. Existing canonical pole and rifle-style sling only; no socket, saddle tabs, physics changes, motion changes, game or desktop.'},indent=2)+'\n',encoding='utf-8')
line='2026-10-11 Sol CLAIM R155 Border Rider saddle SIDE correction: owns art/border_rider/review/saddle_side_r155 and exact U-BOR-01/current/design/checklist evidence. Author rejects R154 top socket; extra shaft must extend down alongside the RIGHT saddle side, close to rider. Freeze rejected source/media. Static position review before motion; original R147 actors/fists/cape/materials/actions protected. No new mount, physics, runtime/export/install/game/desktop.'
with (R/'WORK_LOG.md').open('ab') as f:f.write(('\n'+line+'\n').encode())
print('R154 source/media unchanged; R155 claimed as static saddle-side placement correction.')
