"""Actual shaft geometry diagnostics, never change a scene."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);o=bpy.data.objects['Lord_Drawn_Spathion'];co,_=gk.world_mesh(o)
inv=o.matrix_world.inverted();q=np.array([list(inv@Vector(v)) for v in co]);r=np.sqrt(q[:,0]**2+q[:,1]**2)
print('## Shaft bounds',q.min(0).tolist(),q.max(0).tolist(),'worldscale',list(o.matrix_world.to_scale()),flush=True)
for z in [.7,1.2]:
 ids=np.where(abs(q[:,2]-z)<.15)[0]
 print('## Grip section',z,len(ids),'radius min max',r[ids].min(),r[ids].max(),flush=True)
 # Independent point-to-cylinder depth rather than trusting donor face normals.
 a=bpy.data.objects['Male_Peasant_Arms'];v,_=gk.world_mesh(a);names={g.index:g.name for g in a.vertex_groups}
 s='l' if z==.7 else 'r'
 for d in ['index','middle','ring','pinky','thumb']:
  ids=[x.index for x in a.data.vertices if sum(g.weight for g in x.groups if names[g.group].startswith(d+'_') and names[g.group].endswith('_'+s))>.5]
  points=np.array([list(inv@Vector(v[i])) for i in ids]);rad=np.sqrt(points[:,0]**2+points[:,1]**2)
  print('## Digit radial distances',s,d,float(rad.min()),float(np.quantile(rad,.1)),flush=True)
