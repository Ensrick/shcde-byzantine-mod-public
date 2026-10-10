import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path('C:/CodexArtBackups/lord-varangian/neck_guard_r17/v1')
scene=bpy.context.scene;scene.frame_set(660);bpy.context.view_layer.update()
names=['CC0_Head_Only','Varangian_Armour_Throat','Male_Peasant_Body','Varangian_Armour_Torso','Lord_R14_Lamellar_Torso','Lord_R16_Close_Back_Cloak']
report={};arrays={}
for name in names:
 ob=bpy.data.objects[name];v,t=gk.world_mesh(ob);arrays[name]=v
 near=v[(v[:,2]>1.32)&(v[:,2]<1.46)]
 report[name]=dict(vertices=len(v),near_count=len(near),near_min=near.min(axis=0).tolist() if len(near) else None,near_max=near.max(axis=0).tolist() if len(near) else None,materials=[m.name if m else '' for m in ob.data.materials])
np.savez_compressed(out/'surfaces.npz',**arrays)
(out/'anatomy.json').write_text(json.dumps(report,indent=2));print('## anatomy',json.dumps(report),flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1)
scene.render.film_transparent=False;scene.render.threads=2
for key,d in [('front',Vector((-.3,-4,.08))),('side',Vector((-4,-.15,.08)))]:
 cam=gk.ensure_camera('Lord_R17_'+key);target=Vector((.005,.025,1.48));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.86
 gk.render_png(cam,out/('before_'+key+'.png'),(760,900))
