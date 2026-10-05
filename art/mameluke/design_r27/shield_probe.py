"""Inspect user supplied shield independently; does not alter the rider."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
bpy.ops.wm.read_factory_settings(use_empty=True)
root=Path('D:/CodexArt/shcde-mameluke-design/seljuk_shield_source');bpy.ops.import_scene.fbx(filepath=str(root/'fbx/seljuk-sheild-eagle.fbx'))
obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert obs
material=bpy.data.materials.new('Seljuk_Shield_Original_PBR');material.use_nodes=True;n=material.node_tree.nodes;links=material.node_tree.links;bs=n.get('Principled BSDF');bs.inputs['Metallic'].default_value=.30;bs.inputs['Alpha'].default_value=1
for file,socket,space in [('sheild-diffuse.png','Base Color','sRGB'),('sheild-mat Roughness.png','Roughness','Non-Color'),('sheild-mat Normal.png','Normal','Non-Color')]:
 im=bpy.data.images.load(str(root/'textures'/file));im.colorspace_settings.name=space;im.pack();tex=n.new('ShaderNodeTexImage');tex.image=im
 if socket=='Normal':normal=n.new('ShaderNodeNormalMap');links.new(tex.outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],bs.inputs['Normal'])
 else:links.new(tex.outputs['Color'],bs.inputs[socket])
details=[];pts=[]
for o in obs:
 o.data.materials.clear();o.data.materials.append(material);a=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices]);pts.extend(a.tolist());details.append({'object':o.name,'vertices':len(o.data.vertices),'polygons':len(o.data.polygons),'world_min':a.min(axis=0).tolist(),'world_max':a.max(axis=0).tolist(),'matrix':list(map(list,o.matrix_world))})
a=np.array(pts);center=Vector((a.min(axis=0)+a.max(axis=0))/2);size=float(max(a.max(axis=0)-a.min(axis=0)))*1.2
dest=root/'prepared.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');cam=gk.ensure_camera('Shield_Donor_Review')
for label,d in [('yminus',(0,-1,.1)),('yplus',(0,1,.1)),('xminus',(-1,0,.1)),('xplus',(1,0,.1)),('zplus',(0,.1,1))]:gk.aim_camera(cam,center,Vector(d).normalized(),size);gk.render_png(cam,root/f'{label}.png',(600,600));print('## shield rendered',label,flush=True)
(H/'shield_probe.json').write_text(json.dumps({'source':str(root/'fbx/seljuk-sheild-eagle.fbx'),'sha256':hashlib.sha256((root/'fbx/seljuk-sheild-eagle.fbx').read_bytes()).hexdigest(),'prepared':str(dest),'objects':details,'center':list(center),'size':size,'textures':'User download supplied diffuse, roughness, normal; original maps reconstructed from local files'},indent=2));print('## shield probe',json.dumps(details),flush=True)
