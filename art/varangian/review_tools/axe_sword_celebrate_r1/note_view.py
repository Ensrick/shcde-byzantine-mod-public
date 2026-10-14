"""Manual attestation, called only after the named images were actually opened."""
import json,hashlib,sys,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_sword_celebrate_r1';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt.json').read_text());m=json.loads((O/'media_receipt.json').read_text());p=O/'inspection_progress.json';x=json.loads(p.read_text()) if p.exists() else {'candidate_sha256':b['candidate_sha256'],'views':{}};assert x['candidate_sha256']==b['candidate_sha256'];name=sys.argv[1];assert name in ['game','quarter','side','proof'];record={'opened_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Sol attestation after actual image-tool inspection, not automated visual certification.'}
if name=='proof':
 assert len(m['proof'])==12
 for filename,digest in m['proof'].items():assert sha(O/'proof'/filename)==digest
 record.update(tiles=m['proof'],inspection='Twelve individual native480x576 proof PNGs opened using image tool; overview sheet not used as visual evidence.')
else:
 assert len(m[name]['banks'])==6
 for q in m[name]['banks']:assert sha(O/q['file'])==q['sha256']
 record.update(frames=131,banks=m[name]['banks'])
x['views'][name]=record;p.write_text(json.dumps(x,indent=2)+'\n');print('ACTUAL_OPENED_VIEW_RECORDED',name)
