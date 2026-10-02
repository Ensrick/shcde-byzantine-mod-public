"""Inspect the current horse, neck/head centers and eyes; source unchanged."""
import os,sys,json,shutil
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/barding_r3/_work'
sys.path[:0]=[str(R/'runtime/preview/tools'),str(R/'art/hoplite/sprites'),str(R/'art/tools')]
os.environ['CLOAK_CHECKS']='0'
import unit_cataphract_kenchoo as unit
p=unit.Posing();OUT.mkdir(parents=True,exist_ok=True);p.cloth_cache=OUT/'cloak';p.cloth_cache.mkdir(exist_ok=True)
for fam in 'AB':
 n=f'cloth_{p.fingerprint[:16]}_idle_{fam}.npz'
 src=R/'art/cataphract/review/rest_idle_r1/_work/cloth_cache'/n
 if src.exists():shutil.copyfile(src,p.cloth_cache/n)
p.pose('idle_A',1,False);sc=p.st.sc;hc=p.cc.hc;mesh=sc.horse_mesh
head=(sc.horse.matrix_world@sc.horse.pose.bones['Head'].matrix).inverted()
eyes={}
for name in ('Kenchoo_Sphere','Kenchoo_Sphere.001'):
 ob=bpy.data.objects.get(name)
 if ob:
  verts,_=hc.ac.world_mesh(ob);q=np.array([list(head@Vector(v)) for v in verts])
  eyes[name]={'centre':q.mean(0).tolist(),'min':q.min(0).tolist(),'max':q.max(0).tolist()}
coords=np.array([list(v.co) for v in mesh.data.vertices]);gn={g.index:g.name for g in mesh.vertex_groups}
regions={}
for name in ('Back','BackShoulder.L','BackShoulder.R','Tail1','Tail','Head','Neck3'):
 ids=[v.index for v in mesh.data.vertices if any(gn[g.group]==name and g.weight>.5 for g in v.groups)]
 q=coords[ids]
 regions[name]={'count':len(ids),'min':q.min(0).tolist(),'max':q.max(0).tolist()} if len(ids) else {'count':0}
data={'eyes_in_head_frame':eyes,'regions':regions,'bones':{b.name:{'head':list(b.head_local),'tail':list(b.tail_local)} for b in sc.horse.data.bones},'horse_bounds':{'min':coords.min(0).tolist(),'max':coords.max(0).tolist()}}
(OUT/'anatomy.json').write_text(json.dumps(data,indent=2));print('## anatomy',data,flush=True)
