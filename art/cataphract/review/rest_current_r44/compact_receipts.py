"""Keep raw motion observations local; concise public receipts keep their hashes."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;WORK=HERE/'_work';WORK.mkdir(exist_ok=True)
for name in ['probe','manifest','full_horse_manifest','framing_manifest']:
    path=HERE/(name+'.json');data=json.loads(path.read_text())
    if isinstance(data.get('observations'),list):
        raw=WORK/(name+'_observations.json');raw.write_text(json.dumps(data['observations'],indent=2))
        data['observations']={'local_file':str(raw.relative_to(HERE)),
            'sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'phase_count':len(data['observations'])}
    data['motion']={k:v for k,v in data['motion'].items() if k not in ['samples','source_bone_order']}
    path.write_text(json.dumps(data,indent=2))
print('Raw observations retained locally; input hashes and phase checks remain in receipts')
