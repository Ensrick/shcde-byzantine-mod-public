"""Complete approved action, equipped shield-grip detail or full side, 3 seconds."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/hoplite/sprites')]
import common as h,render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256'];rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:];view=args[0];assert view in ('shield_grip','throw_side')
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.device='CPU';scene.render.threads=2;scene.render.resolution_x=512;scene.render.resolution_y=512
cam=bpy.data.objects.new('R85 motion review camera',bpy.data.cameras.new('R85 motion camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO'
scene.frame_set(58);bpy.context.view_layer.update()
if view=='shield_grip':
 shield=bpy.data.objects['Vanguard_Kite_Shield'];normal=shield.matrix_world.to_3x3().col[1].normalized();focus=rig.matrix_world@((rig.pose.bones['upperarm_l'].head+rig.pose.bones['hand_l'].head)/2);offset=-normal*4;cam.data.ortho_scale=1.15
else:
 root=bpy.data.objects['Shared_Humanoid_Height'];root.rotation_euler.z=math.pi/2;focus=Vector((0,.1,1.2));e=math.radians(23);offset=Vector((0,-6*math.cos(e),6*math.sin(e)));cam.data.ortho_scale=4.4
cam.location=focus+offset;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
out=Path(m['raw_render_root'])/'motion'/view;out.mkdir(parents=True,exist_ok=True);frames=list(range(1,121,2))
for f in frames:
 scene.frame_set(f);bpy.context.view_layer.update();scene.render.filepath=str(out/f'p{f:03d}.png');bpy.ops.render.render(write_still=True);print('## R85 motion',view,f,flush=True)
(HERE/f'{view}_camera_receipt.json').write_text(json.dumps({'scene_sha256':m['sha256'],'frames':frames,'camera_location':list(cam.location),'focus':list(focus),'ortho_scale':cam.data.ortho_scale,'render_root':str(out),'resolution':[512,512],'engine':'CYCLES','samples':12,'timing':'Every two frames of 40fps; 60 images with 50ms per frame, complete 3000ms loop','hidden_equipment':False},indent=2)+'\n')
