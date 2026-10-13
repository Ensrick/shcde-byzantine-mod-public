"""Archive owned worker evidence; saved artifacts, not session labels, establish result."""
import shutil,json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];L=R/'art/varangian/_scratch/logs';records=[]
tags=['br_r156_forward_A','br_r156_forward_B','br_r156_forward_C','br_r156_forward_D','br_r156_forward_E','br_r156_forward_F','br_r156_forward_G','br_r156_clock_probe_A','br_r156_dense_clock_A','br_r156_dense_clock_B','br_r156_render_B_G','br_r156_audit_B_G']
for tag in tags:
 for suffix in ('.log','.err'):
  p=L/(tag+suffix)
  if not p.exists():continue
  q=O/(tag+suffix+'.txt');shutil.copy2(p,q);records.append({'worker':tag,'log':q.name,'sha256':hashlib.sha256(q.read_bytes()).hexdigest()})
(O/'WORKER_EVIDENCE.json').write_text(json.dumps({'logs':records,'completion_authority':'G saved source SHA + complete B native metadata + saved B quarter-phase audit. Early worker launches and failed paths do not establish completion.'},indent=2)+'\n',encoding='utf-8');print('Owned worker logs archived:',len(records))
