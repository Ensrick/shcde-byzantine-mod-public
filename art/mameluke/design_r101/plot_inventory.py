from pathlib import Path
import json,numpy as np
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
z=np.load(H/'surface_inventory.npz');report=json.loads((H/'surface_inventory.json').read_text(encoding='utf-8'))
w=np.array(report['axis']['wrist']);d=np.array(report['axis']['direction']);u=np.cross(d,[0,0,1]);u/=np.linalg.norm(u);v=np.cross(d,u)
basis=np.array([d,u,v]).T
im=Image.new('RGB',(1800,800),'#e8e8e8');draw=ImageDraw.Draw(im);colors={'hand':'#27ae60','suit':'#8e44ad','bracer':'#d35400'};boundaries={}
dimensions=[(0,1),(0,2),(1,2)]
def xy(point,panel,dim):return (panel*600+330+point[dim[0]]*1800,400-point[dim[1]]*1800)
for key,col in colors.items():
 points=(z[key+'_world']-w)@basis;tri=z[key+'_tri'];edges=set(tuple(sorted(e)) for p in tri for e in [(p[0],p[1]),(p[1],p[2]),(p[2],p[0])]);segments=points[np.array(list(edges))]
 boundary=(z[key+'_weldworld']-w)@basis;b=z[key+'_boundary']
 adj={}
 for i,j in b:adj.setdefault(int(i),set()).add(int(j));adj.setdefault(int(j),set()).add(int(i))
 remaining=set(adj);parts=[]
 while remaining:
  seed=remaining.pop();seen={seed};queue=[seed]
  while queue:
   i=queue.pop()
   for j in adj[i]-seen:seen.add(j);queue.append(j);remaining.discard(j)
  p=boundary[sorted(seen)];parts.append({'vertices':sorted(seen),'bounds':[p.min(0).tolist(),p.max(0).tolist()],'mean':p.mean(0).tolist(),'degree':sorted(set(len(adj[i]) for i in seen))})
 boundaries[key]=parts
 for panel,dim in enumerate(dimensions):
  for seg in segments:draw.line([xy(p,panel,dim) for p in seg],fill=col,width=1)
  for seg in boundary[b]:draw.line([xy(p,panel,dim) for p in seg],fill=col,width=3)
  draw.text((panel*600+20,20),str(dim)+' '+str(colors),fill='black')
  center=xy([0,0,0],panel,dim);draw.ellipse((center[0]-4,center[1]-4,center[0]+4,center[1]+4),fill='black')
im.save(H/'source_anatomy.png')
(H/'boundary_components.json').write_text(json.dumps({'basis':basis.tolist(),'components':boundaries},indent=2),encoding='utf-8')
for k,rows in boundaries.items():print(k,[(len(r['vertices']),np.round(r['bounds'],3).tolist()) for r in rows])
