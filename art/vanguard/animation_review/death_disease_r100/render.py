"""R100 melee death: R95's render settings and camera-fitting method over all 24 native poses."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/hoplite/sprites'));import render_sprites as rs
args=sys.argv[sys.argv.index('--')+1:];kit='javelin3' if 'javelin3' in args else 'sword';args=[v for v in args if v!='javelin3'];prefix='javelin3_' if kit=='javelin3' else ''
m=json.loads((HERE/f'manifest_{kit}.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
scene=bpy.context.scene;cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=480;scene.render.resolution_y=480
cam=bpy.data.objects.new('R100 Review Camera',bpy.data.cameras.new('R100 Camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO'
# Neutral floor is review-only and makes contact visible; original saved materials stay intact.
floor=bpy.data.objects.get('Ground')
if floor:floor.hide_render=False
frames=m['native_phase_source_frames'];points=[]
visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.name!='Ground']
for f in frames:
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 for o in visible:
  ev=o.evaluated_get(dg);points.extend(ev.matrix_world@Vector(c) for c in ev.bound_box)
probe='probe' in args;views=[v for v in args if v!='probe'] or ['front_quarter','side','rear_quarter']
bank={}
for view in views:
 az={'front_quarter':-30,'side':90,'rear_quarter':150}[view];theta=math.radians(az);offset=Vector((math.sin(theta),-math.cos(theta),math.tan(math.radians(24))))*6
 quat=(-offset).to_track_quat('-Z','Y');right=quat@Vector((1,0,0));up=quat@Vector((0,1,0));forward=quat@Vector((0,0,-1))
 xs=[p.dot(right) for p in points];ys=[p.dot(up) for p in points];zs=[p.dot(forward) for p in points]
 focus=right*((min(xs)+max(xs))/2)+up*((min(ys)+max(ys))/2)+forward*((min(zs)+max(zs))/2)
 cam.location=focus+offset;cam.rotation_euler=quat.to_euler();cam.data.ortho_scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.12
 bank[view]=dict(location=list(cam.location),focus=list(focus),ortho_scale=cam.data.ortho_scale)
 out=Path(m['raw_render_root'])/('probe' if probe else 'frames')/view;out.mkdir(parents=True,exist_ok=True)
 indices=[0,7,13,23] if probe else list(range(24))
 for idx in indices:
  f=frames[idx];scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();scene.render.filepath=str(out/f'p{idx:02d}.png');bpy.ops.render.render(write_still=True);print('## R100 render',view,idx,flush=True)
 (HERE/f'{prefix}{view}_{"probe_" if probe else ""}receipt.json').write_text(json.dumps(dict(sha256=m['sha256'],view=view,indices=indices,source_frames=[frames[i] for i in indices],camera=bank[view],render_root=str(out),resolution=[480,480],samples=6,preview='75ms phases; native phase 24 held for four entries plus a 1-second review hold. Timing mapping subject to in-game QA'),indent=2)+'\n')
(HERE/(prefix+'camera_bank_'+'_'.join(views)+'.json')).write_text(json.dumps(bank,indent=2)+'\n')
