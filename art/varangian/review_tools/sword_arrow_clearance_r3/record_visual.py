"""Record an explicit completed self-review of a packaged view; never infer it."""
import json,sys
from datetime import datetime,timezone
from common import *
assert len(sys.argv)==3,'Supply the inspected view and actual observations'
view,observations=sys.argv[1:];assert view in ('game','quarter','side') and observations
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
media=json.loads((OUT/'media_receipt.json').read_text());rec=media[view]
assert rec['candidate_sha256']==r['candidate_sha256'] and len(rec['frames'])==163
for name,digest in rec['frames'].items():assert sha(OUT/'frames'/view/name)==digest
for bank in rec['banks']:assert sha(OUT/bank['path'])==bank['sha256']
state=json.loads((OUT/'visual_review_progress.json').read_text()) if (OUT/'visual_review_progress.json').exists() else {'candidate_sha256':r['candidate_sha256'],'reviewer':'Sol/Codex, self-review','author_review':'pending','views':{}}
assert state['candidate_sha256']==r['candidate_sha256'] and view not in state['views']
state['views'][view]={'utc':datetime.now(timezone.utc).isoformat(),'frames':[0,162],'native_frames_inspected':163,'banks':{bank['path']:bank['sha256'] for bank in rec['banks']},'observations':observations}
record('visual_review_progress.json',state)
if set(state['views'])=={'game','quarter','side'}:
 state.update(native_frames_inspected=489,banks_inspected={name:digest for item in state['views'].values() for name,digest in item['banks'].items()},limits='Sequential native-bank pixel self-review; 2000x2000 banks displayed at1600x1600, final13-frame banks at2000x1200. Key initial/impact/settling native PNGs viewed at400px as listed per view. No independent review or real-time video playback; no subframe/depth/self-contact or game certification.')
 record('visual_review.json',state)
print('EXPLICIT_VISUAL_REVIEW_RECORDED',view)
