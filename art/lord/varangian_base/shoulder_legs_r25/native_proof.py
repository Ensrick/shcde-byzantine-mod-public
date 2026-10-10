"""Actual latest native sample diagnostic; not a completed-animation review."""
import bpy,json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);root=Path('C:/CodexArtBackups/lord-varangian/shoulder_legs_r25/native_v1');d=np.load(root/'checkpoint.npz');f=int(d['frame']);v=d['positions'][-1];native=bpy.data.objects['Lord_R25_Native_Cape'];faces=[tuple(p.vertices) for p in native.data.polygons];native.hide_render=True
for ob in bpy.data.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False;m.show_render=False
bpy.context.scene.frame_set(f);bpy.context.view_layer.update();mesh=bpy.data.meshes.new('Actual R25 native checkpoint');mesh.from_pydata(v.tolist(),[],faces);mesh.update();mesh.materials.append(native.data.materials[0]);display=bpy.data.objects.new('R25 native actual checkpoint',mesh);bpy.context.scene.collection.objects.link(display)
for p in mesh.polygons:p.use_smooth=True
m=display.modifiers.new('2mm cloth sample','SOLIDIFY');m.thickness=.002;m.offset=0
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s=bpy.context.scene;s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,direction in [('quarter',(3,-4,.14)),('side',(4,0,.14))]:
 cam=gk.ensure_camera('R25 native checkpoint '+name);target=Vector((0,.03,1.22));cam.location=target+Vector(direction);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.25;gk.render_png(cam,out/(name+'.png'),(720,720));print('## R25 diagnostic native sample',f,name,flush=True)
(out/'receipt.json').write_text(json.dumps(dict(status='Actual native checkpoint; diagnostic only',native_frame=f,body_phase=240+f%120),indent=2))
