"""Highlight connected shoulder-strap parts and their attached fittings."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
p=HERE/'_source/baseline.blend';assert hashlib.sha256(p.read_bytes()).hexdigest()=='bf2cf94c85ae955d2f882a24b18794f50140eb362426293617f8ca3015514f09'
bpy.ops.wm.open_mainfile(filepath=str(p));armor=bpy.data.objects['Mameluke_Original_Lamellar_Leather_R3']
parts=json.loads((HERE.parent/'design_r1/_work/regions.json').read_text());selected_ids=[15,16,17,18,19,26,27,30]
ids={i for k in selected_ids for i in parts[k]['vertices']}
assert len(ids)==419,len(ids)
mat=bpy.data.materials.new('Shoulder_Belt_Selection_Proof');mat.use_nodes=True
nt=mat.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(1,.06,.015,1);out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],out.inputs['Surface'])
armor.data=armor.data.copy();slot=len(armor.data.materials);armor.data.materials.append(mat)
faces=[]
for face in armor.data.polygons:
 if set(face.vertices)<=ids:face.material_index=slot;faces.append(face.index)
assert len(faces)>100
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b')
bpy.context.scene.render.use_motion_blur=False;bpy.context.scene.render.use_border=False
cam=gk.ensure_camera('Shoulder_Belt_Selection')
for name,d in [('front',(0,1,-.10)),('rear',(0,-1,-.10))]:
 gk.aim_camera(cam,Vector((0,-.32,1.84)),Vector(d).normalized(),.87)
 gk.render_png(cam,HERE/'_work'/f'selected_belt_{name}.png',(500,500))
(HERE/'selection.json').write_text(json.dumps({'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'armor':armor.name,'connected_parts':selected_ids,'vertices':sorted(ids),'selected_vertices':len(ids),'selected_faces':len(faces),'scope':'Diagonal shoulder belt front/back, gold fittings and chest buckle; waist belt already masked. Other armor and arm/shield straps not selected.'},indent=2))
print('## highlighted shoulder strap',len(ids),'vertices',len(faces),'faces',flush=True)
