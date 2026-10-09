"""Read actual costume binding; no scene changes."""
import bpy,json
from pathlib import Path
H=Path(__file__).resolve().parent
rows={}
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    rows[o.name]={'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,
                  'matrix_world':[list(r) for r in o.matrix_world],
                  'matrix_basis':[list(r) for r in o.matrix_basis],
                  'mods':[(m.name,m.type,getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers],
                  'groups':[(g.name,sum(1 for v in o.data.vertices if any(w.group==g.index and w.weight>.1 for w in v.groups))) for g in o.vertex_groups]}
(H/'equipment_bind_u.json').write_text(json.dumps(rows,indent=2)+'\n')
for n,v in rows.items():
    print(n,v['parent_type'],v['parent_bone'],v['mods'],v['groups'][:20])
