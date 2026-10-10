import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'));import gear_kit as gk
out=Path('C:/CodexArtBackups/lord-varangian/head_fit_r15/v4');out.mkdir(exist_ok=True)
bpy.context.scene.frame_set(660)
v,t=gk.world_mesh(bpy.data.objects['CC0_Head_Only']);head=BVHTree.FromPolygons(v,t,all_triangles=True)
changes={}
for name in ('Lord_Helmet_Cylinder.001','Lord_Helmet_Sphere.001'):
 ob=bpy.data.objects[name];inverse=ob.matrix_world.inverted();changed=[]
 for vertex in ob.data.vertices:
  p=ob.matrix_world@vertex.co
  if p.y<.019 or p.z<1.455:continue
  center=Vector((.018,.035,p.z));direction=p-center;distance=direction.length
  if distance<.01:continue
  direction.normalize();hit,normal,index,ray_distance=head.ray_cast(center,direction,.3)
  if hit is None:continue
  new_distance=max(distance,ray_distance+.014)
  delta=new_distance-distance
  if delta>1e-6:
   assert delta<.034,(name,vertex.index,delta)
   vertex.co=inverse@(center+direction*new_distance);changed.append(dict(index=vertex.index,delta_m=delta))
 ob.data.update();changes[name]=changed
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Lord_Head_Fit_R15.blend'))
(out/'rear_fit_receipt.json').write_text(json.dumps({'status':'PROPOSED','source':'../v2/Lord_Head_Fit_R15.blend','changes':changes,'method':'Local radial rear shell fit to evaluated head, 14mm vertex margin; source frontplate/crown/pose/materials unchanged. Vertex clearance alone does not prove triangle clearance.'},indent=2))
print('## Rear shell fitted', {n:len(r) for n,r in changes.items()},flush=True)
sys.path[:0]=[str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import render_sprites as rs,game_team_tint
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1)
scene=bpy.context.scene;scene.cycles.use_denoising=True;scene.cycles.denoiser='OPENIMAGEDENOISE';scene.render.film_transparent=False;scene.render.threads=2
for key,d in [('front',Vector((-.5,-4,.05))),('side',Vector((-4,-.15,.05)))]:
 cam=gk.ensure_camera('Lord_R15_'+key);target=Vector((.012,.02,1.54));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.71
 gk.render_png(cam,out/('fit_'+key+'.png'),(720,720))

