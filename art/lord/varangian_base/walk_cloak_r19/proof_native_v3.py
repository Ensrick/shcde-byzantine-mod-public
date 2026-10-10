"""Diagnostic latest native sample; never save or call a still a complete action."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19');d=np.load(root/'native_v3/latest.npz');frame=int(d['frame']);v=d['positions'];out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
native=bpy.data.objects['Lord_R19_Animated_Collision_Native_Cloak'];native.hide_render=True
for ob in bpy.data.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False;m.show_render=False
bpy.context.scene.frame_set(frame);bpy.context.view_layer.update();mesh=bpy.data.meshes.new('Exact native diagnostic');mesh.from_pydata(v.tolist(),[],[tuple(p.vertices) for p in native.data.polygons]);mesh.update();mesh.materials.append(native.data.materials[0])
for p in mesh.polygons:p.use_smooth=True
ob=bpy.data.objects.new('Exact native sample '+str(frame),mesh);bpy.context.scene.collection.objects.link(ob);m=ob.modifiers.new('2mm native sample shell','SOLIDIFY');m.thickness=.002;m.offset=0
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s=bpy.context.scene;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.render.film_transparent=False;s.render.threads=2
for name,direction in [('quarter',Vector((3,-4,.16))),('side',Vector((4,0,.16)))]:
 cam=gk.ensure_camera('R19 native proof '+name);target=Vector((0,.035,1.04));cam.location=target+direction;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.18;gk.render_png(cam,out/(name+'.png'),(520,560))
(out/'receipt.json').write_text(json.dumps(dict(status='DIAGNOSTIC native still only',body_frame=frame,native_frame=frame),indent=2));print('## R19 native proof',frame,flush=True)
