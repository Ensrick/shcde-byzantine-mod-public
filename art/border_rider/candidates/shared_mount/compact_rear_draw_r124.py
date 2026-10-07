"""R124 compact/portable receipts; never change native scenes, caches or pixels."""
import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4]
O=R/'art/border_rider/review/rear_draw_r124';C=R/'art/border_rider/review/cape_rear_draw_r124'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def normalize(v):
    if isinstance(v,dict):return {normalize(k):normalize(x) for k,x in v.items()}
    if isinstance(v,list):return [normalize(x) for x in v]
    if isinstance(v,str):
        s=v.replace('\\','/')
        aliases=[(R.as_posix()+'/', ''),(str((C/'_work').resolve()).replace('\\','/')+'/',(C/'_work').relative_to(R).as_posix()+'/')]
        for prefix,replacement in aliases:
            if s.lower().startswith(prefix.lower()):return replacement+s[len(prefix):]
    return v
def main():
    p=O/'build_receipt.json';r=json.loads(p.read_text())
    if 'sampled_proof' not in r:
        details={k:r.pop(k) for k in ('baseline_samples','solved_frames')}
        for k in ('checks','direction_checks'):details[k+'_samples']=r[k].pop('samples')
        proof=O/'_work/sampled_motion_proof.json';proof.write_text(json.dumps(details,indent=2)+'\n',encoding='utf-8')
        r.update(sampled_proof=proof.relative_to(R).as_posix(),sampled_proof_sha256=sha(proof),sampled_proof_fields=list(details));p.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    files=list(O.glob('*.json'))+list(C.glob('*.json'));mapping={}
    for p in files:
        old=sha(p);p.write_text(json.dumps(normalize(json.loads(p.read_text())),indent=2)+'\n',encoding='utf-8');mapping[old]=sha(p)
    def hashes(v):
        if isinstance(v,dict):return {k:hashes(x) for k,x in v.items()}
        if isinstance(v,list):return [hashes(x) for x in v]
        return mapping.get(v,v) if isinstance(v,str) else v
    for _ in range(12):
        updates={}
        for p in files:
            old=sha(p);r=json.loads(p.read_text());new=hashes(r)
            if new!=r:p.write_text(json.dumps(new,indent=2)+'\n',encoding='utf-8');updates[old]=sha(p)
        if not updates:break
        mapping.update(updates)
    else:raise RuntimeError('Receipt hash dependency cycle')
    print('R124 metadata compact and portable; native artifacts unchanged')
if __name__=='__main__':main()
