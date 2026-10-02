"""Read the accepted Hospitaller arrow with Blender 5.2; export portable mesh data only."""
import bpy,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;OUT=HERE/'r1';OUT.mkdir(parents=True,exist_ok=True)
source=Path('C:/Users/danjo/source/repos/shcde-military-orders/out/hospitaller-trial/hospitaller-arrow-death-r2-larger.blend')
sha=hashlib.sha256(source.read_bytes()).hexdigest();assert sha=='6415495fd44b46b7ab8a00e6178d58f1402696357fbff033aeb48d7596be9041'
bpy.ops.wm.open_mainfile(filepath=str(source));obj=bpy.data.objects['Hospitaller_Chest_Arrow'];bpy.context.scene.frame_set(0)
data={'source':str(source),'source_sha256':sha,'object':obj.name,'scale_to_uniform_body':.4,'entry_local_z_source':.3,'entry_local_z_target':.12,'vertices':[[float(c)*.4 for c in v.co] for v in obj.data.vertices],'faces':[list(f.vertices) for f in obj.data.polygons],'material_indices':[f.material_index for f in obj.data.polygons],'materials':[],'provenance':'Accepted Hospitaller Arrow Size R2. Exact 24-vertex mesh and material pigments, uniformly converted from x2.5 authoring units to the shared uniform body. No purchased knight meshes copied.'}
for m in obj.data.materials:
 p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');data['materials'].append({'name':m.name,'base_color':list(p.inputs['Base Color'].default_value),'roughness':float(p.inputs['Roughness'].default_value),'metallic':float(p.inputs['Metallic'].default_value)})
(OUT/'knight_arrow.json').write_text(json.dumps(data,indent=2),encoding='utf-8');print('ARROW INTAKE',len(data['vertices']),data['materials'],flush=True)
