"""Read-only atlas proof of the donor shoulder assembly and attached straps."""
import importlib.util
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
path=HERE.parents[1]/'review/tools/atlas_clip.py'
spec=importlib.util.spec_from_file_location('hoplite_selection_clip',path)
clip=importlib.util.module_from_spec(spec);spec.loader.exec_module(clip)
original=clip.rs.remap_render_materials
def selected(config):
 report=original(config)
 obj=bpy.data.objects['Hoplite_Guard_Torso']
 faces=[p for p in obj.data.polygons if p.material_index==3]
 vertices={v for p in faces for v in p.vertices}
 assert len(faces)==7484 and len(vertices)==7543
 mat=obj.data.materials[3].copy();mat.name='DIAGNOSTIC_shoulders_and_attached_straps'
 nodes=mat.node_tree.nodes;nodes.clear();em=nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(.03,.8,.1,1.)
 out=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(em.outputs[0],out.inputs['Surface'])
 obj.data.materials[3]=mat
 print('## Selected shoulders/straps:',len(faces),'faces,',len(vertices),'vertices',flush=True)
 return report
clip.rs.remap_render_materials=selected
clip.main()
