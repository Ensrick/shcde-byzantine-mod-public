"""Read-only render of Nordwar's original download, with its original maps."""
from pathlib import Path
import sys, json, math, hashlib
import bpy
import numpy as np
from mathutils import Vector, Matrix

OUT=Path(__file__).resolve().parent
R=OUT.parents[3]
SRC=R/'art/varangian/gear/_source/nordwar_armour/source/model/model.blend'
TEX=R/'art/varangian/gear/_source/nordwar_armour/textures'
before=hashlib.sha256(SRC.read_bytes()).hexdigest()
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk, render_sprites as rs
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
frames=OUT/'frames';frames.mkdir(exist_ok=True)
for ob in list(bpy.data.objects):
 if ob.type!='MESH':bpy.data.objects.remove(ob,do_unlink=True)
meshes=list(bpy.context.scene.objects)
turn=Matrix.Translation((0,0,.896))@Matrix.Rotation(math.pi,4,'Z')@Matrix.Scale(90,4)
for ob in meshes:
 ob.matrix_world=turn@ob.matrix_world
 key={'Torso':'Torso','Helmet':'Helmet','Gauntlets_Boots':'BG'}[ob.name]
 mat=bpy.data.materials.new('Original_'+key);mat.use_nodes=True
 bs=mat.node_tree.nodes.get('Principled BSDF');nt=mat.node_tree
 nodes={}
 for kind in ['albedo','metallic','roughness','normal']:
  n=nt.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(TEX/(key+'_'+kind+('.png' if kind=='normal' else '.jpeg'))),check_existing=True)
  if kind!='albedo':n.image.colorspace_settings.name='Non-Color'
  nodes[kind]=n
 for kind,socket in [('albedo','Base Color'),('metallic','Metallic'),('roughness','Roughness')]:nt.links.new(nodes[kind].outputs['Color'],bs.inputs[socket])
 normal=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(nodes['normal'].outputs['Color'],normal.inputs['Color']);nt.links.new(normal.outputs['Normal'],bs.inputs['Normal'])
 ob.data.materials.clear();ob.data.materials.append(mat)
 for p in ob.data.polygons:p.material_index=0
bpy.context.view_layer.update()
rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b')
scene=bpy.context.scene;scene.render.threads=2;scene.render.use_motion_blur=False
cam=gk.ensure_camera('Original_Nordwar_Inspection')
views=[]
for label,loc,target,scale in [
 ('front_full',(0,-5,1.0),(0,0,.92),2.10),
 ('front_waist',(0,-5,.95),(0,0,.96),.84),
 ('side_waist',(5,0,.95),(0,0,.96),.84),
 ('back_waist',(0,5,.95),(0,0,.96),.84)]:
 direction=(Vector(target)-Vector(loc)).normalized()
 gk.aim_camera(cam,Vector(target),direction,scale)
 path=frames/(label+'.png');gk.render_png(cam,path,(700,850))
 views.append({'label':label,'image':str(path.relative_to(R))})
 print('## original rendered',label,flush=True)
assert before==hashlib.sha256(SRC.read_bytes()).hexdigest()
(OUT/'receipt.json').write_text(json.dumps({'source':str(SRC.relative_to(R)),'source_sha256':before,'scope':'Original source meshes, transforms for presentation only; original full-resolution maps; no source or candidate saved','views':views},indent=2))
print('## original source unchanged',flush=True)
