"""Clear multi-angle static arm checkpoint, not a completed walk review."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/hoplite/sprites')]
import common as h,render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256']
rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text())
rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.resolution_x=768;scene.render.resolution_y=768;scene.render.threads=2
cam=bpy.data.objects.new('R89 Pose Camera',bpy.data.cameras.new('R89 Pose Camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.1;focus=Vector((0,0,1.15))
out=Path(m['raw_render_root'])/'review';out.mkdir(exist_ok=True)
for view,az in [('front',0),('shield_side',85),('rear',165),('sword_side',-85)]:
 theta=math.radians(az);cam.location=focus+Vector((6*math.sin(theta),-6*math.cos(theta),.5));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(out/f'pose_{view}_r89.png');bpy.ops.render.render(write_still=True)
print('## R89 four static angles rendered',str(out),flush=True)
