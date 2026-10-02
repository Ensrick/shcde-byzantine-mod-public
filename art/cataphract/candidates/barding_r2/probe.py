"""Inspect existing horse anatomy without altering production inputs."""
import sys, os, json
from pathlib import Path
import bpy, numpy as np
R=Path(__file__).resolve().parents[4]
sys.path[:0]=[str(R/'runtime/preview/tools'),str(R/'art/hoplite/sprites'),str(R/'art/tools')]
os.environ['CLOAK_CHECKS']='0'
import unit_cataphract_kenchoo as unit
p=unit.Posing();p.cloth_cache=R/'art/cataphract/review/barding_r2/_work/cloak'
p.pose('idle_A',1,False)
st=p.st;sc=st.sc;hp={b.name:b.matrix.copy() for b in sc.horse.pose.bones}
out=R/'art/cataphract/review/barding_r2/_work';out.mkdir(parents=True,exist_ok=True)
mesh=sc.horse_mesh;names={g.index:g.name for g in mesh.vertex_groups}
coords=np.array([list(v.co) for v in mesh.data.vertices]);regions={}
for name in ['Head','Neck1','Neck2','Neck3','Body']:
 ids=[v.index for v in mesh.data.vertices if any(names[g.group]==name and g.weight>.5 for g in v.groups)]
 q=coords[ids]
 regions[name]={'count':len(ids),'min':q.min(0).tolist(),'max':q.max(0).tolist()} if len(q) else {'count':0}
data={'horse_transform':list(map(list,sc.horse.matrix_world)),'horse_bones':{b.name:{'head':list(b.head_local),'tail':list(b.tail_local),'matrix':list(map(list,b.matrix_local))} for b in sc.horse.data.bones},'mesh_transform':list(map(list,mesh.matrix_world)),'regions':regions,'panels':[{k:list(v) if k in ['ta','tb','m0','n0','u0','h0'] else v for k,v in d.items() if k not in ['w','block']} for d in st.skirt.panels]}
(out/'anatomy.json').write_text(json.dumps(data,indent=2))
print('## anatomy',regions,flush=True)
