"""Fitted-source timing observations; saved-scene seam/attachment checks are separate."""
import json,math,hashlib
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_relaxed_idle_r1';f=O/'fitted.json';r=json.loads(f.read_text(encoding='utf-8'));rows=r['rows'];names=['spine_01','spine_02','spine_03','neck_01','Head'];metrics={}
def angle(a,b):
 a=np.array(a);b=np.array(b);a/=np.linalg.norm(a);b/=np.linalg.norm(b);return math.degrees(2*math.acos(np.clip(abs(a@b),-1,1)))
for n in names:
 moves=[angle(a['body'][n]['q'],b['body'][n]['q']) for a,b in zip(rows,rows[1:])];metrics[n]={'maximum_sample_step_degrees':max(moves),'end_start_angle_degrees':angle(rows[0]['body'][n]['q'],rows[-1]['body'][n]['q']),'first_step_degrees':moves[0],'last_step_degrees':moves[-1]};assert max(moves)<1 and metrics[n]['end_start_angle_degrees']<1e-4
out={'candidate_sha256':json.loads((O/'build_receipt.json').read_text(encoding='utf-8'))['candidate_sha256'],'fitted_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'samples':len(rows),'source_sample_step_output_frames':.6,'metrics':metrics,'limits':['Fitted quaternion samples only; not a clinical angle limit or full posed-mesh velocity certificate.','Saved scene actual181half-frame checks and visual native banks remain separate evidence.']};(O/'continuity.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('IDLE_SOURCE_CONTINUITY',metrics)
