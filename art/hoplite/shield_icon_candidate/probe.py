import bpy,json,sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path('art/hoplite/actions').resolve()))
import b2_common as b2
obj=bpy.data.objects[b2.SHIELD];me=obj.data
paint=[p for p in me.polygons if obj.material_slots[p.material_index].material.name=='team_colour']
rows=[]
for p in paint:
 for li in p.loop_indices:
  co=me.vertices[me.loops[li].vertex_index].co;uv=me.uv_layers.active.data[li].uv
  rows.append({'co':list(co),'uv':list(uv)})
report={'object':obj.name,'dimensions':list(obj.dimensions),'matrix_world':[list(r) for r in obj.matrix_world],'slot_names':[s.material.name for s in obj.material_slots],'paint_faces':len(paint),'paint_vertices':len({v for p in paint for v in p.vertices}),'uv_layers':[l.name for l in me.uv_layers],'rows':rows,'material_nodes':[(n.name,n.type,n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in bpy.data.materials['team_colour'].node_tree.nodes]}
Path('art/hoplite/shield_icon_candidate/selection.json').write_bytes(json.dumps(report,indent=2).encode())
print('## shield selection',report['paint_faces'],report['paint_vertices'],report['uv_layers'],report['material_nodes'])
