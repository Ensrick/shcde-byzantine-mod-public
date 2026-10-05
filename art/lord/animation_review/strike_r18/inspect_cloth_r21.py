"""Render a recorded raw cloth checkpoint without rerunning physics."""
import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent;ART=P.parents[2];sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
OUT=Path(bpy.data.filepath).parent;raw=np.load(OUT/'cloth_latest.npz');f=int(raw['frame']);scene=bpy.context.scene
for ob in bpy.data.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
cape=bpy.data.objects['Lord_R21_Cloth_Solver_Cape']
for m in cape.modifiers:
 if m.type!='SOLIDIFY':m.show_viewport=m.show_render=False
cape.data.vertices.foreach_set('co',raw['positions'].ravel());cape.data.update();cape.hide_render=False
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.use_denoising=True
hp=ART/'lord/model_edits/hammered_helmet_r37.py';ns={'__file__':str(hp)};exec(compile(hp.read_text().split("if MODE=='build':")[0],str(hp),'exec'),ns);ns['tint']()
cam=gk.ensure_camera('R21 raw cloth contact review');cam.data.ortho_scale=3.5;scene.frame_set(f);bpy.context.view_layer.update()
for n,loc in {'side':(-6,0,1.7),'rear':(0,6,1.7),'quarter':(-4,-6,1.7)}.items():
 cam.location=loc;cam.rotation_euler=(Vector((-.10,-.3,1.2))-cam.location).to_track_quat('-Z','Y').to_euler();gk.render_png(cam,OUT/f'raw_{f:03d}_{n}.png',(360,480));print('## raw cloth rendered',f,n,flush=True)
