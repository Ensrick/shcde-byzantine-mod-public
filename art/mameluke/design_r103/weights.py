"""Resolve donor bracer anatomical weight names before any fitting."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));import cuff_fit as f
import bpy,json,numpy as np
f.open_source();ob=bpy.data.objects[f.CUFF];names={g.index:g.name for g in ob.vertex_groups}
z=np.load(f.H/'inventory.npz');v=z['bracer_world'];t,rad=f.c.inside(v)
ids={int(z['bracer_raw'][i]) for i in np.unique(z['bracer_tri']) if -.09<t[i]<.055 and rad[i]<.095}
rows=[{'id':i,'weights':[(names[w.group],w.weight) for w in ob.data.vertices[i].groups]} for i in sorted(ids)]
totals={}
for row in rows:
 for n,w in row['weights']:totals[n]=totals.get(n,0)+w
(f.H/'weight_inventory.json').write_text(json.dumps({'count':len(ids),'groups':names,'totals':totals,'vertices':rows},indent=2),encoding='utf-8')
print('## cuff candidate region',len(ids),'weight totals',totals,flush=True)
