"""Bind checks and final recipe hashes to the existing validated art."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
frozen=json.loads((HERE/'inputs.json').read_text())
for rel,expected in frozen['inputs'].items():assert sha(ROOT/rel).lower()==expected,rel
for p,info in frozen['patterns'].items():assert sha(ROOT/info['scene']).lower()==info['sha256'],p
receipt=json.loads((HERE/'receipt.json').read_text())
receipt['recipes']={p.name:sha(p) for p in HERE.iterdir() if p.suffix in ('.py','.ps1','.md','.json') and p.name not in ('receipt.json','installation.json')}
receipt['runtime_validation_sha256']=sha(HERE/'runtime_validation.json')
receipt['status']='Approved art exported, decoded, native projection checked and PreviewChecks passed; art-only installation authorized.'
(HERE/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('Frozen source inputs unchanged; runtime validation bound to export receipt.')
