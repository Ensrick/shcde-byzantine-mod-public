"""Identify the actual layered left shoulder and preserve exact failed views."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(exist_ok=False,parents=True);source=Path(bpy.data.filepath);assert hashlib.sha256(source.read_bytes()).hexdigest()=='2c9563a8f0f5feae3830516c7693c1b439a5099dd18ecedea16167dc458c8882'
s=bpy.context.scene;s.frame_set(257);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cape=bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay'];cv,cf=gk.world_mesh(cape);ct=BVHTree.FromPolygons(cv,cf,all_triangles=True);report={}
for name in ['Male_Peasant_Arms','Varangian_Armour_Torso','Varangian_Armour_BG','Lord_R14_Lamellar_Torso']:
 o=bpy.data.objects[name];v,f=gk.world_mesh(o);pairs=ct.overlap(BVHTree.FromPolygons(v,f,all_triangles=True));points=np.array([v[f[j]].mean(axis=0) for i,j in pairs]);report[name]=dict(vertices=len(o.data.vertices),faces=len(o.data.polygons),materials=[m.name if m else None for m in o.data.materials],attributes=[(a.name,a.domain,a.data_type) for a in o.data.attributes],modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render) for m in o.modifiers],cape_pairs=len(pairs),cape_contact_bounds=[points.min(0).tolist(),points.max(0).tolist()] if len(points) else None)
(out/'inventory.json').write_text(json.dumps(dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),frame=257,anatomy='Character left is +X; forward -Y; up +Z',objects=report),indent=2));print('## R24 shoulder inventory',json.dumps(report),flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
cam=gk.ensure_camera('R24 layered left shoulder');target=Vector((.105,-.02,1.38));cam.location=target+Vector((2.3,-4,.2));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.67
states={'normal':[],'no_cape':[cape.name],'no_donor_padding':['Varangian_Armour_Torso'],'no_chest':['Lord_R14_Lamellar_Torso'],'bare_shirt':['Lord_R14_Lamellar_Torso','Varangian_Armour_Torso',cape.name]}
for label,names in states.items():
 old={n:bpy.data.objects[n].hide_render for n in names}
 for n in names:bpy.data.objects[n].hide_render=True
 gk.render_png(cam,out/(label+'.png'),(720,720))
 for n,value in old.items():bpy.data.objects[n].hide_render=value
 print('## R24 isolated shoulder view',label,flush=True)
print('## R24 shoulder diagnosis complete',flush=True)
