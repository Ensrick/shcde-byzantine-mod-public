"""Cheap visible pose diagnostic before complete motion rendering."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/hoplite/sprites')]
import common as h,render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256'];rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.resolution_x=768;scene.render.resolution_y=768;scene.render.threads=2
cam=bpy.data.objects.new('R88 Probe',bpy.data.cameras.new('R88 Probe'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=3.5;focus=Vector((0,0,1.15))
for view,az in [('front',0),('side',90)]:
 theta=math.radians(az);cam.location=focus+Vector((6*math.sin(theta),-6*math.cos(theta),1));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(Path(m['raw_render_root'])/f'probe_{view}.png');bpy.ops.render.render(write_still=True)
print('## R88 probe', {n:list(p.head) for n,p in rig.pose.bones.items() if n in ('upperarm_l','lowerarm_l','hand_l')}, [(n,bpy.data.objects[n].hide_render,bpy.data.objects[n].hide_viewport,bpy.data.objects[n].hide_get()) for n in ('Male_Peasant_Arms','Vanguard_Fantasy_Scale_Torso_Skirt_R17')],flush=True)
