from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
names=['missing_output_parent.py.txt','proofs_a.log','proofs_a.err']
record={'failure':'Proof job stopped before any image: owned output parent absent because this round reuses a native and has no build step.','correction':'Create owned missing output ancestors; existing stage refusal and immutable source remain protected.','files':{n:hashlib.sha256((H/n).read_bytes()).hexdigest() for n in names},'native_source_sha256':'c5a5ec5d82aa5dad806a60291a863fce1213b67e7edec48adfa087477a825a53','installed':False}
(H/'failure_receipt.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
