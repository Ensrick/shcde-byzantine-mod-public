"""Restore the original Quaternius face atlas and attach its CC0 beard.

Bounded appearance edit on the frozen R10 scene; no anatomy/pose changes.
"""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import beard_source_helper as bm, gear_kit as gk, render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H.parent/'design_r10/manifest.json').read_text());source=Path(m['candidate'])
assert sha(source)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
bpy.context.view_layer.update()
names=('CC0_Head_Only','CC0_Eyes','CC0_Eyebrows')
worlds={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
poses=lambda:{o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
pose=poses()
def fp(o):
 rows=[[v.co[:] for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons],[[u.uv[:] for u in l.data] for l in o.data.uv_layers],[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices]]
 return hashlib.sha256(json.dumps(rows).encode()).hexdigest()
geometry={o.name:fp(o) for o in bpy.context.scene.objects if o.type=='MESH'}
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH' and o.name not in names}
bm.SOURCE=H/'_source';bm.OBJECT='Mameluke_CC0_Black_Beard_R11'
beard=bm.apply(bpy.data.objects['Shared_Humanoid_CC0_Rig'])
def atlas_material(name,image_name,roughness):
 mat=bpy.data.materials.new(name);mat.use_nodes=True
 nodes=mat.node_tree.nodes;links=mat.node_tree.links
 shader=nodes.get('Principled BSDF');shader.inputs['Roughness'].default_value=roughness;shader.inputs['Metallic'].default_value=0
 tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(H/'_source/assets'/image_name),check_existing=False);tex.image.pack()
 uv=nodes.new('ShaderNodeUVMap');uv.uv_map='UVMap';links.new(uv.outputs['UV'],tex.inputs['Vector']);links.new(tex.outputs['Color'],shader.inputs['Base Color'])
 return mat
materials=[atlas_material('Mameluke_Quaternius_Dark_Skin_R11','T_Superhero_Male_Dark.png',.82),atlas_material('Mameluke_Quaternius_Brown_Eyes_R11','T_Eye_Brown.png',.38)]
brow=bpy.data.materials.new('Mameluke_Black_Eyebrows_R11');brow.use_nodes=True
brow.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.009,.007,.006,1)
brow.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.7
materials.append(brow)
for name,mat in zip(names,materials):
 obj=bpy.data.objects[name];assert len(obj.material_slots)==1
 obj.material_slots[0].link='OBJECT';obj.material_slots[0].material=mat
def verify():
 for name,w in worlds.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
 assert poses()==pose
 for name,value in geometry.items():assert fp(bpy.data.objects[name])==value,name
 for name,value in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[name].material_slots]==value,name
 for name in names:assert bpy.data.objects[name].material_slots[0].material.use_nodes
verify()
(H/'_work').mkdir(exist_ok=True);candidate=H/'_work/Mameluke_Quaternius_Face_Black_Beard_R11.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);candidate_sha=sha(candidate)
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update();verify()
manifest={'source':str(source),'source_sha256':m['candidate_sha256'],'candidate':str(candidate),'candidate_sha256':candidate_sha,'face_objects':list(names),'face_source':'Quaternius Universal Base Characters, original Dark skin atlas / brown eyes / original head UVMap','face_cause':'All three face objects were assigned non-node Cataphract_Coif material','beard':beard,'geometry_uv_weights_preserved':len(geometry),'world_transforms_preserved':len(worlds),'both_rig_poses_preserved':True,'other_material_bindings_preserved':len(bindings),'sabre_r10_preserved':True,'author_review':'pending','coverage':'Static appearance candidate only; no animation, sprites or game deployment'}
(H/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## saved face',json.dumps(manifest),flush=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,20);rs.setup_lights(cfg,'hoplite-b')
sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_R11_Face_Review');receipt=[]
views=[('front',(.01,-.33,2.25),(0,1,-.06),.65,(650,700)),('quarter',(.01,-.33,2.25),(.6,1,-.06),.65,(650,700)),('side',(.01,-.33,2.25),(1,0,-.06),.65,(650,700)),('mounted',(0,-.05,1.36),(.6,1,-.10),3.4,(800,900))]
for view,target,d,scale,res in views:
 gk.aim_camera(cam,Vector(target),Vector(d).normalized(),scale)
 p=H/'review'/f'{view}.png';gk.render_png(cam,p,res);receipt.append({'view':view,'path':str(p),'sha256':sha(p)});print('## rendered',view,flush=True)
(H/'review/media_receipt.json').write_text(json.dumps({'candidate_sha256':candidate_sha,'views':receipt},indent=2))
