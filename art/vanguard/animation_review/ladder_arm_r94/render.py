"""Complete current-material climb across two rungs, fixed multi-angle cameras."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/hoplite/sprites')]
import common as h,render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256'];rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=512;scene.render.resolution_y=512
cam=bpy.data.objects.new('R94 Review Camera',bpy.data.cameras.new('R94 Camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=3.15;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
args=sys.argv[sys.argv.index('--')+1:];probe='probe' in args;views=[v for v in args if v!='probe'] or ['front_quarter','side','rear_quarter','sword_side']
for view in views:
 az={'front_quarter':-25,'side':85,'sword_side':-85,'rear_quarter':145}[view];theta=math.radians(az);e=math.radians(13);focus=Vector((0,-.8,1.45));offset=Vector((math.sin(theta),-math.cos(theta),math.tan(e)))*6
 cam.location=focus+offset;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
 out=Path(m['raw_render_root'])/('probe' if probe else 'frames')/view;out.mkdir(parents=True,exist_ok=True);frames=[1,49,97,133] if probe else list(range(1,289,6))
 old=HERE/f'{view}_receipt.json';reusable=set()
 if not probe and old.exists():
  prior=json.loads(old.read_text());assert prior['sha256']==m['sha256'] and prior['render_root']==str(out)
  assert prior['resolution']==[512,512] and prior['samples']==6 and prior['camera']==list(cam.location) and prior['focus']==list(focus) and prior['ortho_scale']==cam.data.ortho_scale
  reusable=set(prior['frames'])
 for f in frames:
  if f in reusable and (out/f'p{f:03d}.png').is_file():continue
  scene.frame_set(f);bpy.context.view_layer.update();scene.render.filepath=str(out/f'p{f:03d}.png');bpy.ops.render.render(write_still=True);print('## R94 render',view,f,flush=True)
 r=dict(view=view,sha256=m['sha256'],frames=frames,preview_fps=10 if not probe else 5,render_root=str(out),camera=list(cam.location),focus=list(focus),ortho_scale=cam.data.ortho_scale,resolution=[512,512],samples=6,loop_note=m['loop_note']);(HERE/f'{view}_{"probe_" if probe else ""}receipt.json').write_text(json.dumps(r,indent=2)+'\n')
