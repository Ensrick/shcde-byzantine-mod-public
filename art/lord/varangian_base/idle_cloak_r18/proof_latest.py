"""Frozen diagnostic only; show latest native geometry on its exact body frame."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
root=Path('C:/CodexArtBackups/lord-varangian/idle_cloak_r18');out=root/'proof_v4';out.mkdir(exist_ok=False)
data=np.load(root/'native_v4/latest.npz');v=data['positions'];frame=int(data['frame']);scene=bpy.context.scene;scene.frame_set(frame);bpy.context.view_layer.update()
old=bpy.data.objects['Lord_R16_Close_Back_Cloak'];mesh=bpy.data.meshes.new('R18 latest native proof');mesh.from_pydata(v.tolist(),[],[tuple(p.vertices) for p in old.data.polygons]);mesh.update();mesh.materials.append(old.data.materials[0])
for p in mesh.polygons:p.use_smooth=True
ob=bpy.data.objects.new('R18 latest native geometry proof',mesh);scene.collection.objects.link(ob);solid=ob.modifiers.new('Actual two millimetre cloth','SOLIDIFY');solid.thickness=.002;solid.offset=0;old.hide_render=True
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);scene.cycles.use_denoising=True;scene.cycles.denoiser='OPENIMAGEDENOISE';scene.render.film_transparent=False;scene.render.threads=2
for key,d in [('front_left',Vector((3,-4,.16))),('rear_left',Vector((3,4,.16)))]:
 cam=gk.ensure_camera('R18 proof '+key);target=Vector((0,.035,1.04));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.18;gk.render_png(cam,out/(key+'.png'),(650,700))
(out/'receipt.json').write_text(json.dumps({'status':'WIP frozen diagnostic, not finished animation','source_body_frame':frame,'source_native_frame':frame,'scope':'Exact latest native sample, no manual repaint/smoothing or candidate save.'},indent=2));print('## R18 proof rendered',frame,flush=True)
