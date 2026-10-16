"""Call only AFTER the root actually opens/inspects both sheets for each case."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys,hashlib
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'TASK.json').read_text())['output']);log=H/'QA_INSPECTION.jsonl';previous=[json.loads(s) for s in log.read_text().splitlines()] if log.exists() else [];seen={r['case'] for row in previous for r in row['cases']};cases=sys.argv[1:];assert cases and len(cases)==len(set(cases)) and not set(cases)&seen;rows=[]
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for case in cases:
    r=json.loads((O/'qa'/(case+'.json')).read_text());assert r['case']==case and sha(r['timeline'])==r['timeline_sha256'] and sha(r['angles'])==r['angles_sha256'];rows.append({k:r[k] for k in ['case','timeline','timeline_sha256','angles','angles_sha256']})
entry={'reviewer':'Sol (ChatGPT Codex), actual root self-review, not independent','at_utc':datetime.now(timezone.utc).isoformat(),'method':'Both complete chronological native-image sheets and full-draw angle sheets opened with view_image and emitted at original detail. Timeline160px panels (all40 phases of all3 streams); angle320px panels. Additional selected native640px proofs separately inspected. No realtime playback claim.','cases':rows,'observations':'Turn, draw, shot and recovery remain coherent in these shown samples; no detached-torso drift observed. Back lance remains present only on lance loadouts. Existing cuff/lining/waist/continuous-cloth and complete sling/cuff contact limitations remain open. This is not author acceptance or continuous collision certification.','author_review':'pending'}
with log.open('a',encoding='utf8',newline='\n') as f:f.write(json.dumps(entry,ensure_ascii=False)+'\n')
print('Recorded actual self-review cases:',len(rows),'total:',len(seen)+len(rows))
