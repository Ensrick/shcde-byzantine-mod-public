import bpy,json
from collections import Counter
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];row=json.loads((O/'fitting_manifest.json').read_bytes())['sources'][0];bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));part=bpy.data.objects['Warrior_Part_Upper'];sources=[o for o in bpy.context.scene.objects if o.type=='MESH' and 'Warrior_Skirt' in o.vertex_groups];records=[]
for source in sources:
 names={g.index:g.name for g in source.vertex_groups};dom=[]
 for v in source.data.vertices:
  weights=[g for g in v.groups if g.group in names];best=max(weights,key=lambda q:q.weight,default=None);dom.append(names[best.group] if best else None)
 records.append({'source':source.name,'vertices':len(source.data.vertices),'groups':dict(Counter(dom)),'attributes':[(a.name,a.domain,a.data_type) for a in part.data.attributes]})
(O/'semantic_inventory.json').write_text(json.dumps(records,indent=2)+'\n');print('## R152 SEMANTICS',json.dumps(records),flush=True)
