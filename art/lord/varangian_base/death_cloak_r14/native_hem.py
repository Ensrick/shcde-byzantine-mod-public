"""Explicit mantle rear-hem sockets, instead of ambiguous nearest-surface anchors."""
import hashlib
from pathlib import Path
base=Path(__file__).with_name('native_death.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='527a09cf10bf99250bcf729162a727e4b378d58cbe05a7c5a62c0ecda1268f68'
code=base.read_text();old='CLOTH_CLOCK_SCALE=2'
binding_code='''if mantle_bind:
 from collections import Counter,defaultdict
 mantle=bpy.data.objects['R2 physical cloak | Shoulder wrap']
 assert not mantle.hide_render
 shell=next(m for m in mantle.modifiers if m.type=='SOLIDIFY')
 shell.show_viewport=False;bpy.context.view_layer.update()
 mv,mt=gk.world_mesh(mantle)
 shell.show_viewport=True;bpy.context.view_layer.update()
 assert len(mv)==1491
 edges=Counter(tuple(sorted((int(f[i]),int(f[(i+1)%len(f)])))) for f in mt for i in range(len(f)))
 adjacency=defaultdict(list)
 for (a,b),count in edges.items():
  if count==1:adjacency[a].append(b);adjacency[b].append(a)
 paths=[]
 for next_id in adjacency[693]:
  path=[693,next_id]
  while path[-1]!=1225:
   choices=[v for v in adjacency[path[-1]] if v!=path[-2]]
   assert len(choices)==1
   path.append(choices[0]);assert len(path)<215
  paths.append(path)
 hem=max(paths,key=lambda p:float(mv[p,1].mean()))
 assert len(hem)==34 and min(mv[hem,1])>.2
 distances=np.r_[0,np.cumsum(np.linalg.norm(np.diff(mv[hem],axis=0),axis=1))]
 distances/=distances[-1]
 for j,u in enumerate(np.linspace(0,1,cols)):
  segment=min(int(np.searchsorted(distances,u,side='right')-1),len(hem)-2)
  segment=max(0,segment);a,b=hem[segment:segment+2]
  t=float((u-distances[segment])/(distances[segment+1]-distances[segment]))
  triangles=[face for face in mt if a in face and b in face]
  assert len(triangles)==1
  ids=np.array(triangles[0],dtype=int);weights=np.array([1-t if v==a else t if v==b else 0 for v in ids])
  tri=mv[ids];n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n/=np.linalg.norm(n)
  sign=1 if n[1]>=0 else -1
  surface_bindings[j]=(ids,weights,sign)
  fitted=weights@tri+n*sign*.012
  delta=fitted-grid[0,j].copy()
  for row in range(4):grid[row,j]+=delta*(1-row/4)
'''
insertion='''
code=code.replace("collider_names=[", "collider_names=['Lord_Mace',",1)
marker=";colliders.append(ob)"
assert code.count(marker)==1
code=code.replace(marker,marker+"\\n if n=='Lord_Mace':ob.collision.thickness_outer=.01")
left=code.index('if mantle_bind:')
right=code.index('N=rows*cols;',left)
code=code[:left]+BINDING_CODE+code[right:]
MANTLE_SURFACE_BIND=True
'''
BINDING_CODE=binding_code
assert code.count(old)==1;code=code.replace(old,insertion+'\n'+old)
exec(compile(code,str(base),'exec'),globals())
report.update(attachment='Explicit34-vertex rear mantle hem resampled to33 pins;12mm outward surface normal',mace_collision_margin_m=.01,displayed_mantle='R2 physical cloak | Shoulder wrap',attachment_hem=hem)
(OUT/'report.json').write_text(json.dumps(report,indent=2))
