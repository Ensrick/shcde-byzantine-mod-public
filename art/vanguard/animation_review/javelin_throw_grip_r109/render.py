"""Full material action from frozen per-view cameras, with grip proof phases."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites')]
import anim_cookbook as ac,render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
ac.play(bpy.data.objects[m['rig']],bpy.data.actions[m['action']]);scene=bpy.context.scene
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=512;scene.render.resolution_y=512
cam=bpy.data.objects.new('R109 Review Camera',bpy.data.cameras.new('R109 Camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
args=sys.argv[sys.argv.index('--')+1:];probe='probe' in args;views=[v for v in args if v!='probe'] or ['front_quarter','side','rear_quarter','sword_side']
frames=[1,17,38,57,58,61,85,121] if probe else list(range(1,121,2));points=[]
for f in frames:
 scene.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 for o in bpy.data.objects:
  if o.type=='MESH' and not o.hide_render and o.name!='Ground':
   ev=o.evaluated_get(dg);points.extend(ev.matrix_world@Vector(c) for c in ev.bound_box)
for view in views:
 az={'front_quarter':-25,'side':85,'rear_quarter':145,'sword_side':-85,'game':-45}[view];elevation=cfg['camera'].get('elevation_deg',35) if view=='game' else 13;theta=math.radians(az);offset=Vector((math.sin(theta),-math.cos(theta),math.tan(math.radians(elevation))))*6
 quat=(-offset).to_track_quat('-Z','Y');right=quat@Vector((1,0,0));up=quat@Vector((0,1,0));forward=quat@Vector((0,0,-1));xs=[p.dot(right) for p in points];ys=[p.dot(up) for p in points];zs=[p.dot(forward) for p in points]
 focus=right*((min(xs)+max(xs))/2)+up*((min(ys)+max(ys))/2)+forward*((min(zs)+max(zs))/2);cam.location=focus+offset;cam.rotation_euler=quat.to_euler();cam.data.ortho_scale=max(2.65,max(max(xs)-min(xs),max(ys)-min(ys))*1.12)
 out=Path(m['raw_render_root'])/('probe' if probe else 'frames')/view;out.mkdir(parents=True,exist_ok=True)
 for f in frames:
  scene.frame_set(f);bpy.context.view_layer.update();scene.render.filepath=str(out/f'p{f:03d}.png');bpy.ops.render.render(write_still=True);print('## R109 render',view,f,flush=True)
 (HERE/f'{view}_{"probe_" if probe else ""}receipt.json').write_text(json.dumps({'view':view,'sha256':m['sha256'],'frames':frames,'preview_fps':20,'render_root':str(out),'camera':list(cam.location),'focus':list(focus),'ortho_scale':cam.data.ortho_scale,'elevation_deg':elevation,'camera_fit':'All actually visible equipped mesh bounds over sampled poses, frozen per view; hidden projectile excluded after source event.','resolution':[512,512],'samples':6},indent=2)+'\n')
