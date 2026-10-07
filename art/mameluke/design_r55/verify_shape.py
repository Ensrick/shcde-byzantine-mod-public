"""Reject inherited scale/shear in a claimed rigid attachment."""
from pathlib import Path
import json,hashlib,numpy as np
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design');O=D/'design_r55'
top=json.loads((D/'design_r51/capture_topology.json').read_text(encoding='utf-8'))['topology']
reference=json.loads((O/'original_reference.json').read_text(encoding='utf-8'))
positions=np.load(O/'rigid_baseline.npz');report={}
for name,q in positions.items():
 faces=top[name] if name in top else reference[name]['faces']
 edges=np.array(sorted({tuple(sorted((f[i],f[(i+1)%len(f)]))) for f in faces for i in range(len(f))}))
 assert len(edges)>0 and edges.max()<q.shape[1]
 lengths=np.linalg.norm(q[:,edges[:,0]]-q[:,edges[:,1]],axis=-1)
 error=float(np.abs(lengths-lengths[:1]).max()*1000)
 report[name]={'edges_checked':len(edges),'phases_checked':len(q),'max_edge_length_change_mm':error}
 assert error<.001,(name,error)
source=D/'design_r42/Mameluke_Ruddy_gold_Lance_Clear_Sheathed_Hilt_R42.blend'
report['original_r42_sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
assert report['original_r42_sha256']=='3b1bed2fff23489a4a84f8f170de594da59de4ed63fa76466a1e2cf4160a5dcc'
report['coverage']='32 native integer phases; original armor edge lengths preserved; no full collision pass'
(H/'preservation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,indent=2))
