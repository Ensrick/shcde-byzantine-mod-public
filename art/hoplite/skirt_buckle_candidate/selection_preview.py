"""Read-only source proof of the slit mail strip and buckle."""
import importlib.util,json
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('waist_selection_clip',HERE.parent/'review/tools/atlas_clip.py')
clip=importlib.util.module_from_spec(spec);spec.loader.exec_module(clip)
original=clip.rs.remap_render_materials
def selected(config):
 report=original(config);data={}
 mat=bpy.data.materials.new('DIAGNOSTIC_strip_and_buckle');mat.use_nodes=True;nodes=mat.node_tree.nodes;nodes.clear()
 em=nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(.03,.8,.1,1.);out=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(em.outputs[0],out.inputs['Surface'])
 for name in ['Byzantine_Mail_Front_Slit_Liner','Shared_Humanoid_Rectangular_Buckle']:
  obj=bpy.data.objects[name];assert len(obj.data.polygons)>0;data[name]={'vertices':len(obj.data.vertices),'faces':len(obj.data.polygons)}
  for i in range(len(obj.data.materials)):obj.data.materials[i]=mat
 assert data['Byzantine_Mail_Front_Slit_Liner']=={'vertices':24,'faces':14}
 (HERE/'selection.json').write_bytes(json.dumps(data,indent=2).encode());print('## Selected strip and buckle',data,flush=True)
 return report
clip.rs.remap_render_materials=selected
clip.main()
