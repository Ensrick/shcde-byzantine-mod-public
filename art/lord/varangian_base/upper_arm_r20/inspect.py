"""Read-only inventory of actual sleeve/arm visibility in the rejected walk."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
from mathutils import Vector
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
bones={b.name:dict(head=list(rig.matrix_world@b.head),tail=list(rig.matrix_world@b.tail)) for b in rig.pose.bones if any(t in b.name.lower() for t in ['arm','hand','clav'])}
rows={}
for n in ['Male_Peasant_Arms','Male_Peasant_Body','Varangian_Armour_Torso','Varangian_Armour_BG']:
 ob=bpy.data.objects[n];q,t=gk.world_mesh(ob);groups={g.index:g.name for g in ob.vertex_groups}
 row=dict(raw_vertices=len(ob.data.vertices),raw_polygons=len(ob.data.polygons),evaluated_vertices=len(q),evaluated_triangles=len(t),visible=not ob.hide_render,groups=list(groups.values()),modifiers=[],arm_groups={})
 for m in ob.modifiers:
  item=dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render)
  if m.type=='MASK':item.update(group=m.vertex_group,invert=m.invert_vertex_group,threshold=m.threshold)
  if m.type=='BOOLEAN':item.update(operation=m.operation,object=m.object.name if m.object else None)
  row['modifiers'].append(item)
 for side in ['l','r']:
  candidates=[g.index for g in ob.vertex_groups if 'upperarm' in g.name.lower() and g.name.lower().endswith('_'+side)]
  indices=[v.index for v in ob.data.vertices if sum(g.weight for g in v.groups if g.group in candidates)>.5]
  row['arm_groups'][side]=dict(count=len(indices),raw_indices=indices)
 rows[n]=row
report=dict(source=bpy.data.filepath,source_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),bones=bones,objects=rows)
(out/'inventory.json').write_text(json.dumps(report,indent=2))
print('## R20 inventory',json.dumps({n:{k:v for k,v in d.items() if k not in ['groups','arm_groups']} for n,d in rows.items()}),flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',Vector((0,-4,.1))),('quarter',Vector((3,-4,.1))),('rear',Vector((-3,4,.1)))]:
 cam=gk.ensure_camera('R20 arm baseline '+name);target=Vector((0,-.05,1.24));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.05;gk.render_png(cam,out/(name+'.png'),(720,720))
print('## R20 baseline views complete',flush=True)
