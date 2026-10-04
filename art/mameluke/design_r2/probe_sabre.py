import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path.insert(0,str(R/'art/mameluke/asset_review_r1'));import preview_assets as base
base.clear();p=HERE/'_source/sabre/model/Mameluke_Saber.dae';bpy.ops.wm.collada_import(filepath=str(p));objects=[o for o in bpy.data.objects if o.type=='MESH']
for m in {s.material for o in objects for s in o.material_slots if s.material}:
 m.use_nodes=True;nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 for fn,target in [('Sword_albedo.png','Base Color'),('Sword_metallic.png','Metallic'),('Sword_roughness.png','Roughness'),('Sword_normal.png','Normal')]:
  n=nt.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(HERE/'_source/sabre/textures'/fn),check_existing=True)
  for link in list(bs.inputs[target].links):nt.links.remove(link)
  if target!='Base Color':n.image.colorspace_settings.name='Non-Color'
  if target=='Normal':norm=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(n.outputs['Color'],norm.inputs['Color']);nt.links.new(norm.outputs[0],bs.inputs[target])
  else:nt.links.new(n.outputs['Color'],bs.inputs[target])
 bs.inputs['Alpha'].default_value=1
report=[]
for o in objects:
 pts=np.array([o.matrix_world@v.co for v in o.data.vertices]);report.append({'name':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'bounds':[pts.min(axis=0).tolist(),pts.max(axis=0).tolist()],'matrix_world':list(map(list,o.matrix_world)),'materials':[m.name for m in o.data.materials]})
(HERE/'_work/sabre_inventory.json').write_text(json.dumps(report,indent=2));base.OUT=HERE/'_work/sabre_preview';base.OUT.mkdir(exist_ok=True)
base.render_group('sabre',objects,views=[('A',(0,-1,.1)),('B',(0,0,-1))])
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'_work/sabre_source.blend'),compress=True)
print('## SABRE',json.dumps(report),flush=True)
