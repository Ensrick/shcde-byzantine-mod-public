"""R96 renders with R95's exact camera bank and settings: blood phases 21-24 plus control phase 20.

Phases 1-20 are unchanged from R95 (pool hidden before frame 51); phase 20 is rendered
again only to prove the render matches R95's own frame, so R95 frames can be reused.
"""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/hoplite/sprites'));import render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
bank=json.loads((HERE.parent/'death_arrow_r95/camera_bank.json').read_text())
scene=bpy.context.scene;cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=480;scene.render.resolution_y=480
cam=bpy.data.objects.new('R95 Review Camera',bpy.data.cameras.new('R95 Camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO'
floor=bpy.data.objects.get('Ground')
if floor:floor.hide_render=False
frames=m['native_phase_source_frames'];indices=[19,20,21,22,23]
for view,c in bank.items():
 az={'front_quarter':-30,'side':90,'rear_quarter':150}[view];theta=math.radians(az);offset=Vector((math.sin(theta),-math.cos(theta),math.tan(math.radians(24))))*6
 quat=(-offset).to_track_quat('-Z','Y');cam.location=Vector(c['location']);cam.rotation_euler=quat.to_euler();cam.data.ortho_scale=c['ortho_scale']
 assert (Vector(c['focus'])+offset-cam.location).length<1e-4
 out=Path(m['raw_render_root'])/'frames'/view;out.mkdir(parents=True,exist_ok=True)
 for idx in indices:
  f=frames[idx];scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();scene.render.filepath=str(out/f'p{idx:02d}.png');bpy.ops.render.render(write_still=True);print('## R96 render',view,idx,flush=True)
 (HERE/f'{view}_receipt.json').write_text(json.dumps(dict(sha256=m['sha256'],view=view,indices=indices,control_index=19,source_frames=[frames[i] for i in indices],camera=c,camera_source='death_arrow_r95/camera_bank.json',render_root=str(out),resolution=[480,480],samples=6),indent=2)+'\n')
