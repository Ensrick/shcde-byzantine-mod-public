"""Keep sampled motion proof ignored; retain hash-linked compact review metadata."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
OUT=HERE.parents[1]/'review/medium_stab_r120'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    path=OUT/'build_receipt.json';r=json.loads(path.read_text(encoding='utf-8'))
    if 'sampled_proof' in r:
        assert sha(REPO/r['sampled_proof'])==r['sampled_proof_sha256'];return
    details={k:r.pop(k) for k in ('baseline_samples','solved_frames')}
    for k in ('checks','direction_checks'):
        details[k+'_samples']=r[k].pop('samples')
    proof=OUT/'_work/sampled_motion_proof.json'
    proof.write_text(json.dumps(details,indent=2),encoding='utf-8',newline='\n')
    r.update(sampled_proof=proof.relative_to(REPO).as_posix(),sampled_proof_sha256=sha(proof),sampled_proof_fields=list(details))
    path.write_text(json.dumps(r,indent=2),encoding='utf-8',newline='\n')
    print('R120 compact receipt',path.stat().st_size,'bytes; native samples remain hash-linked in ignored scratch')
if __name__=='__main__':main()
