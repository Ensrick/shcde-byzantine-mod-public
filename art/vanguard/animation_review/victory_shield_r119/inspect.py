import bpy,json,sys
from pathlib import Path
from mathutils import Vector
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-victory-shield-r119');out.mkdir(parents=True,exist_ok=True)
rows=[]
for f in [1,13,37,49,61,73,85]:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update()
 objs=[]
 for o in bpy.context.scene.objects:
  if o.type!='MESH' or o.hide_render or not ('Shield' in o.name or 'shield' in o.name):continue
  vs=[v.co for v in o.data.vertices]
  lo=[min(v[i] for v in vs) for i in range(3)];hi=[max(v[i] for v in vs) for i in range(3)]
  extrema={str(i):{'lo_world':list(o.matrix_world@min(vs,key=lambda v:v[i])),'hi_world':list(o.matrix_world@max(vs,key=lambda v:v[i]))} for i in range(3)}
  objs.append({'name':o.name,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'basis':[list(r) for r in o.matrix_basis],'world':[list(r) for r in o.matrix_world],'lo':lo,'hi':hi,'extrema':extrema,'modifiers':[(x.name,x.type) for x in o.modifiers]})
 rows.append({'frame':f,'objects':objs})
(out/'inventory.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows[0],indent=2))
