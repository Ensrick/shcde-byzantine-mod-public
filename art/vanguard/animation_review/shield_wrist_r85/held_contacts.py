"""Fresh-load full action contact checks and multi-angle review, no game writes."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites')]
import common as h,gear_kit as gk,render_sprites as rs
args=(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []) or ['check']
m=json.loads((HERE.parent/'javelin_start_wider_r79/manifest.json' if args[0].endswith('_before') else HERE/'manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']];scene=bpy.context.scene;h.c.ac.play(rig,bpy.data.actions[m['action']])
for n,sig in m['geometry'].items():assert h.geometry_signature(bpy.data.objects[n])==sig,n
args=(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []) or ['check']
def tree(n):
 v,t=gk.world_mesh(bpy.data.objects[n]);assert len(v)>0 and len(t)>0,n
 return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
if args[0]=='check':
 targets=['Vanguard_Kite_Shield','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_Belt_Scabbard','Male_Peasant_Feet']
 rows=[];jav=bpy.data.objects['Vanguard_Javelin_Throw']
 for t in range(241):
  f=1+t*.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
  finger=max(Quaternion(q).rotation_difference(rig.pose.bones[n].rotation_quaternion).angle for n,q in m['fingers'].items());assert finger<1e-5,(f,finger)
  hits={};err=None
  if f<58:
   tr=tree(jav.name);hits={n:len(tr.overlap(tree(n))) for n in targets};hits={n:c for n,c in hits.items() if c}
   err=(jav.matrix_world.translation-h.palm(rig).translation).length
   if f==int(f):assert err<.0001,(f,err)
  rows.append({'frame':f,'weapon_surface_overlaps':hits,'grip_error_m':err,'finger_error_rad':finger})
 (HERE/'contact_checks.json').write_text(json.dumps({'sha256':m['sha256'],'samples':241,'targets':targets,'rows':rows,'scope':'Integer and midpoint evaluated triangle intersections, including held weapon versus shield and spare javelins. Intentional palm grip excluded; not continuous collision or artistic certification.'},indent=2))
 print('## contact samples with intersections',sum(bool(r['weapon_surface_overlaps']) for r in rows),flush=True)
else:
 cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,10);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=512;scene.render.resolution_y=512
 cam=bpy.data.objects.new('R75 fixed review camera',bpy.data.cameras.new('R75 camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=4.4
 focus=Vector((0,.1,1.20));e=math.radians(23);cam.location=focus+Vector((0,-6*math.cos(e),6*math.sin(e)));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
 root=bpy.data.objects['Shared_Humanoid_Height'];view=args[0];root.rotation_euler.z=math.radians({'front':0,'quarter':-45,'side':-90,'throw_side':90,'rear':180,'grip':90,'grip_front':0,'grip_before':90,'grip_front_before':0}[view]);frames=[int(x) for x in args[1:]] if len(args)>1 else sorted(set(range(1,121,2)) | set(range(38,75)));folder=Path(m['raw_render_root'])/'frames'/view;folder.mkdir(parents=True,exist_ok=True)
 receipt=HERE/f'{view}_camera_receipt.json'
 cached_hash=json.loads(receipt.read_text()).get('scene_sha256') if receipt.exists() else None
 camera_checks=[]
 for f in frames:
  scene.frame_set(f);bpy.context.view_layer.update();p=folder/f'p{f:03d}.png'
  if view.startswith('grip'):
   focus=(rig.matrix_world@rig.pose.bones['hand_r'].head+rig.matrix_world@rig.pose.bones['upperarm_r'].head)/2;cam.data.ortho_scale=1.0;cam.location=focus+Vector((0,-6*math.cos(e),6*math.sin(e)));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();scene.cycles.samples=16
  bounds=[];dg=bpy.context.evaluated_depsgraph_get()
  for n in m['geometry']:
   obj=bpy.data.objects[n]
   if n=='Ground' or obj.hide_render:continue
   ev=obj.evaluated_get(dg);bounds.extend(world_to_camera_view(scene,cam,ev.matrix_world@Vector(c)) for c in ev.bound_box)
  low=min(min(v.x,v.y) for v in bounds);high=max(max(v.x,v.y) for v in bounds)
  if not view.startswith('grip'):assert low>.01 and high<.99,(view,f,low,high)
  camera_checks.append({'frame':f,'minimum_normalized_xy':low,'maximum_normalized_xy':high,'scope':'Intentional throwing-arm close-up' if view.startswith('grip') else 'Full equipped asset'})
  if not p.exists() or cached_hash!=m['sha256']:scene.render.filepath=str(p);bpy.ops.render.render(write_still=True)
  print('## R85 rendered',view,f,flush=True)
 (HERE/f'{view}_camera_receipt.json').write_text(json.dumps({'scene_sha256':m['sha256'],'view':view,'elevation_degrees':23,'orthographic_scale':cam.data.ortho_scale,'resolution':[512,512],'samples':scene.cycles.samples,'device':'CPU','cpu_threads':2,'bounds':camera_checks},indent=2))
