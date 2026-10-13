"""Complete strict original-binding and actual34-surface input gate."""
from pathlib import Path
import sys,json
OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(OWN/'attachment_review'))
import contact_gate_bilinear as gate
root=Path(sys.argv[-1]); target=root/'exact_gate.json'
assert not target.exists(),'Preserve earlier evidence'
result=gate.check_input(root/'input.npz',root/'inventory.json')
target.write_text(json.dumps(result,indent=2))
print('## R36 bilinear input',result['status'],result['total_contact_pairs'],'pairs',flush=True)
raise SystemExit(0 if result['status']=='PASS' else 2)
