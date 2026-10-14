"""Read original lining's actual raw wrist region and full modifier stack."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
from fit_cuff import skin_world_matrix
f.open_source();ob=bpy.data.objects['Mameluke_R102_Lamellar_Mameluke_Dark_Metal_Lamellar_R8'];names={g.index:g.name for g in ob.vertex_groups};state=[(m,m.show_viewport) for m in ob.modifiers]
mods=[{'name':m.name,'type':m.type,'viewport':m.show_viewport,'render':m.show_render} for m in ob.modifiers]
for m,_ in state:
 if m.type!='ARMATURE':m.show_viewport=False
bpy.context.view_layer.update();v,_=f.mesh(ob);assert len(v)==len(ob.data.vertices);t,rad=f.c.inside(v);rows=[]
for i in np.flatnonzero((t>-.11)&(t<.08)&(rad<.095)):
 vertex=ob.data.vertices[int(i)];weights={names[q.group]:q.weight for q in vertex.groups};rows.append({'id':int(i),'t':float(t[i]),'rad':float(rad[i]),'world':v[i].tolist(),'groups':weights})
for m,visible in state:m.show_viewport=visible
bpy.context.view_layer.update();totals={}
for row in rows:
 for n,weight in row['groups'].items():totals[n]=totals.get(n,0)+weight
(H/'coat_intake.json').write_text(json.dumps({'raw_vertices':len(v),'modifiers':mods,'region_vertices':len(rows),'weight_totals':totals,'points':rows},indent=2),encoding='utf-8');print('## actual lining wrist region',len(rows),mods,totals,flush=True)
