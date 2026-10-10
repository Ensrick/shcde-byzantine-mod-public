"""Read actual visible assembly, rig controls and shader/geometry conflicts."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);source=Path(bpy.data.filepath);assert hashlib.sha256(source.read_bytes()).hexdigest()=='bc52e5044eeb2b940959f83692e13f88117cc35df4c81bb6bd96e66a819e9256'
s=bpy.context.scene;s.frame_set(257);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];meshes={};materials={}
for o in bpy.data.objects:
 if o.type!='MESH' or o.hide_render:continue
 v,f=gk.world_mesh(o)
 if not len(v):continue
 groups={g.index:g.name for g in o.vertex_groups};influences={}
 for vert in o.data.vertices:
  for g in vert.groups:
   name=groups[g.group]
   if name in rig.data.bones and rig.data.bones[name].use_deform:influences[name]=influences.get(name,0)+1
 meshes[o.name]=dict(vertices=len(o.data.vertices),faces=len(o.data.polygons),evaluated_vertices=len(v),evaluated_faces=len(f),bounds=[v.min(0).tolist(),v.max(0).tolist()],groups=influences,materials=[(slot.material.name if slot.material else None,slot.link) for slot in o.material_slots],modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render,preserve_volume=getattr(m,'use_deform_preserve_volume',None),object=getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers])
 for slot in o.material_slots:
  m=slot.material
  if not m or m.name in materials:continue
  materials[m.name]=dict(properties={k:str(m[k]) for k in m.keys()},nodes=[dict(name=n.name,type=n.type,image=getattr(getattr(n,'image',None),'filepath',None),inputs={i.name:list(i.default_value) if hasattr(i.default_value,'__len__') else str(i.default_value) for i in n.inputs if hasattr(i,'default_value')}) for n in m.node_tree.nodes] if m.use_nodes else [],links=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links] if m.use_nodes else [])
bones={p.name:dict(deform=p.bone.use_deform,parent=p.parent.name if p.parent else None,head=list(p.head),tail=list(p.tail),scale=list(p.scale),matrix_scale=list(p.matrix.to_scale()),rotation=list(p.rotation_euler),constraints=[dict(name=c.name,type=c.type,influence=c.influence) for c in p.constraints]) for p in rig.pose.bones if ('arm' in p.name.lower() or 'hand' in p.name.lower() or 'clavicle' in p.name.lower())}
(out/'inventory.json').write_text(json.dumps(dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),meshes=meshes,materials=materials,bones=bones),indent=2));print('## R25 actual rig/layer/material inventory',flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,target,d,scale in [('left_arm',(.17,-.08,1.19),(3,-4,.16),.62),('left_side',(.19,.03,1.23),(4,0,.1),.72),('legs',(0,.04,.48),(2,-4,.1),1.02)]:
 cam=gk.ensure_camera('R25 diagnosis '+name);target=Vector(target);cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;gk.render_png(cam,out/(name+'.png'),(720,720));print('## R25 actual closeup',name,flush=True)
