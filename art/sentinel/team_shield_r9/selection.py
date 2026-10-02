import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import paint_common as c
rig,cam,objects=c.r8.setup_after();c.h.render.HERE=c.HERE
o=bpy.data.objects[c.WOOD];faces=c.selected_faces(o)
mat=bpy.data.materials.new('Selected_front_face_green');mat.use_nodes=True
mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.03,.7,.07,1)
o.data.materials.append(mat);index=len(o.data.materials)-1
for i in faces:o.data.polygons[i].material_index=index
vertices={v for i in faces for v in o.data.polygons[i].vertices}
proof={'object':o.name,'selected_faces':faces,'face_count':len(faces),'vertex_count':len(vertices),'raw_source_normal':'+Z; source boss-facing direction','protected':'rear faces, steel rim/boss, grip, geometry/UV/mount'}
(c.HERE/'selection.json').write_text(json.dumps(proof,indent=2))
c.h.render.render('selection',180);print(json.dumps(proof),flush=True)
