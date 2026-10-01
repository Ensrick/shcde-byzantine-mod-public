"""Source armor anchors highlighted for the two new shoulder straps; read-only."""
import importlib.util,json
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('strap_anchor_clip',HERE.parent/'review/tools/atlas_clip.py')
clip=importlib.util.module_from_spec(spec);spec.loader.exec_module(clip)
original=clip.rs.remap_render_materials

def selected(config):
 report=original(config);obj=bpy.data.objects['Byzantine_Quilted_Cuirass']
 faces=[p for p in obj.data.polygons if .13<abs(p.center.x)<.20 and p.center.z>1.24 and abs(p.center.y)>.07]
 assert len(faces)>0
 mat=bpy.data.materials.new('DIAGNOSTIC_new_strap_armor_anchors');mat.use_nodes=True
 nodes=mat.node_tree.nodes;nodes.clear();em=nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(.03,.8,.1,1.)
 out=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(em.outputs[0],out.inputs['Surface'])
 index=len(obj.data.materials);obj.data.materials.append(mat)
 for f in faces:f.material_index=index
 data={'object':obj.name,'faces':len(faces),'vertices':len({v for f in faces for v in f.vertices}),'face_ids':[f.index for f in faces],'description':'Upper chest/back shoulder-cover attachment zones; green diagnostic only.'}
 buckle=bpy.data.objects['Shared_Humanoid_Rectangular_Buckle'];buckle.data.materials[0]=mat
 data['buckle']={'vertices':len(buckle.data.vertices),'faces':len(buckle.data.polygons)}
 (HERE/'selection.json').write_bytes(json.dumps(data,indent=2).encode())
 print('## Attachment selection',data['faces'],'faces',data['vertices'],'vertices',flush=True)
 return report
clip.rs.remap_render_materials=selected
clip.main()
