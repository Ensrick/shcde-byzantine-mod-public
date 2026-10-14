"""Manual attestation after the named complete frame banks were opened."""
import sys,datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
name=sys.argv[1];p=read('fit_receipt.json');m=read('media_receipt.json');assert name in m;assert len(m[name]['banks'])==7
for q in m[name]['banks']:assert sha(O/q['file'])==q['sha256']
x=read('inspection_progress.json') if (O/'inspection_progress.json').exists() else {'candidate_sha256':p['candidate_sha256'],'views':{}};assert x['candidate_sha256']==p['candidate_sha256'];x['views'][name]={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frames':163,'opened_banks':m[name]['banks'],'scope':'Sol image-tool self-inspection of every chronological native pose. Overview may be scaled by transport; no real-time playback or independent review.'};write('inspection_progress.json',x);print('ACTUALLY_OPENED_DEATH_VIEW',name)
