"""Fresh sampled bounds of retained source plume versus newly fitted arm/weapon skin."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'finish_r1')]
from motion_common import Motion,ac
import finish_common
r=json.loads((HERE/'receipt.json').read_text());old=json.loads((HERE.parent/'r2/receipt.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
m=Motion();plume=bpy.data.objects['IB_Helmet10_plume'];rows=[]
for label,spec in r['pairs'].items():
    if spec['body']==old['pairs'][label]['body']:continue
    for frame in np.linspace(1,spec['range'][1],9 if spec['range'][1]>1 else 1):
        finish_common.pose(r,label,float(frame));p=ac.world_mesh(plume)[0]
        separation={}
        for obj in (bpy.data.objects['Male_Peasant_Arms'],m.prop):
            v=ac.world_mesh(obj)[0];dist=np.maximum(0,np.maximum(p.min(0)-v.max(0),v.min(0)-p.max(0)))
            separation[obj.name]=float(np.linalg.norm(dist))*1000
        rows.append({'action':label,'frame':float(frame),'AABB_separation_mm':separation})
minimum=min(v for row in rows for v in row['AABB_separation_mm'].values())
out={'candidate_sha256':r['candidate_sha256'],'sample_count':len(rows),'minimum_separation_mm':minimum,'rows':rows,
     'limitations':['Positive axis-aligned bound separation establishes disjoint surfaces at sampled times only.',
                   'Source head-local animated plume retained; new translational inertia is not rebaked or certified. Bounds checks cover sampled times only.']}
(HERE/'plume_clearance.json').write_text(json.dumps(out,indent=2)+'\n')
assert minimum>25,('plume near changed arms/weapon',minimum)
print('PLUME CLEARANCE',len(rows),minimum,flush=True)
