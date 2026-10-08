"""Complete fixed-camera production review; no scene writes."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites')]
import anim_cookbook as ac,render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
import hashlib
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text(encoding='utf-8'))
rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=scene.render.resolution_y=512
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
cam=bpy.data.objects.new('R118 Review',bpy.data.cameras.new('R118 Review'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=3.9
view=sys.argv[sys.argv.index('--')+1];az=math.radians({'front_quarter':-25,'sword_side':-85,'rear_quarter':150}[view]);el=math.radians(13);focus=Vector((0,0,1.15))
cam.location=focus+Vector((6*math.sin(az)*math.cos(el),-6*math.cos(az)*math.cos(el),6*math.sin(el)));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
frames=list(range(1,85,2));root=Path(m['raw_render_root'])/'frames'/view;root.mkdir(parents=True,exist_ok=True);assert not list(root.glob('p*.png'))
bounds=[]
for f in frames:
 scene.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();points=[]
 for o in bpy.data.objects:
  if o.type!='MESH' or o.hide_render or o.name=='Ground':continue
  ev=o.evaluated_get(dg);points.extend(world_to_camera_view(scene,cam,ev.matrix_world@Vector(p)) for p in ev.bound_box)
 low=min(min(p.x,p.y) for p in points);high=max(max(p.x,p.y) for p in points);assert low>.01 and high<.99,(f,low,high)
 bounds.append({'frame':f,'min_xy':low,'max_xy':high});scene.render.filepath=str(root/f'p{f:03d}.png');bpy.ops.render.render(write_still=True);print('R118 render',view,f,flush=True)
receipt={'sha256':m['sha256'],'view':view,'camera':list(cam.location),'focus':list(focus),'elevation_deg':13,'azimuth_deg':math.degrees(az),'ortho_scale':3.9,'frames':frames,'preview_fps':12,'render_root':str(root),'resolution':[512,512],'samples':6,'production_lighting':cfg['lighting'],'bounds':bounds}
(HERE/f'{view}_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
