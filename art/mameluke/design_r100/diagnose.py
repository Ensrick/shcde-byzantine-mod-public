from pathlib import Path
import sys,json,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff as c
c.open_source();ids,v,t=c.raw_selection()
rows=[]
for f in np.arange(1,145.1,4):
 c.a.frame(float(f));rows.append(c.contact())
c.a.frame(1)
result={'source_sha256':c.S['scene_sha256'],'selected_raw_vertex_ids':ids.tolist(),'selected_vertices':len(ids),'distal_positions_m':np.quantile(t[ids],[0,.1,.25,.5,.75,.9,1]).tolist(),'baseline':rows,'observed_max_crossings':max(r['crossing_pairs'] for r in rows),'current_cuff_max_distal_m':float(t[ids].max()),'anatomy':'Actual evaluated right lowerarm/hand-weighted scale surfaces and actual descendant-hand/finger-weighted gloved mesh. No raw-index reuse after a Mask modifier.'}
(H/'baseline_contacts.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ['selected_raw_vertex_ids','baseline']},indent=2),flush=True)
