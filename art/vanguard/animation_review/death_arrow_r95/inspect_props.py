import bpy,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
d={}
for name in ('Vanguard_R95_Death_shield','Vanguard_R95_Death_sword','Vanguard_Sword','Vanguard_Kite_Shield','Cube','Vanguard_Belt_Scabbard'):
 o=bpy.data.objects[name];d[name]=dict(parent=o.parent.name if o.parent else None,constraints=[(c.name,c.type) for c in o.constraints],modifiers=[(x.name,x.type,x.object.name if hasattr(x,'object') and x.object else None) for x in o.modifiers],frames=[])
 for f in (0,4,6,12,30,60,82):
  bpy.context.scene.frame_set(f);bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh();z=min((e.matrix_world@v.co).z for v in mesh.vertices);e.to_mesh_clear()
  d[name]['frames'].append(dict(frame=f,z=z,world=[list(r) for r in o.matrix_world],evaluated_world=[list(r) for r in e.matrix_world]))
(HERE/'prop_diagnosis.json').write_text(json.dumps(d,indent=2)+'\n')
for n,v in d.items():print('## PROPS',n,v['modifiers'],v['constraints'],[(r['frame'],round(r['z'],3)) for r in v['frames']])
