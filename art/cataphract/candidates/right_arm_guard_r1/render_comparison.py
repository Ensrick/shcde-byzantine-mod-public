"""Matched cameras show the rejected and corrected actual Blender geometry."""
import bpy,sys,json,math,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3]
OUT=R/'art/cataphract/review/right_arm_guard_r1'
sys.path[:0]=[str(HERE),str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs,safe_pose
record=json.loads((OUT/'manifest.json').read_text())
final=R/record['scene'];bad=R/record['contract']['source']
assert hashlib.sha256(final.read_bytes()).hexdigest()==record['sha256']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];tt=bpy.data.objects['Review_Turntable']
safe_pose.require_safe(rig,record['setup'])
camera_targets={}
for label,facing in [('front',3),('right_side',1),('threequarter',2)]:
 tt.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
 points=np.array([list(rig.matrix_world@rig.pose.bones[n].head) for n in ('upperarm_r','lowerarm_r','hand_r','spine_03','pelvis')])
 target=Vector(points.mean(axis=0));target.z=1.83;camera_targets[label]=(facing,list(target))
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
frames=OUT/'frames';frames.mkdir(exist_ok=True)
views=[]
for version,file in [('before',bad),('after',final)]:
 bpy.ops.wm.open_mainfile(filepath=str(file))
 rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset'])
 scene=bpy.context.scene;scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
 tt=bpy.data.objects['Review_Turntable'];cam=gk.ensure_camera('Arm_Corrected_Matched_Review')
 for n in ('Cataphract_Shield','Cataphract_Native_Cloth_Cloak_R1'):bpy.data.objects[n].hide_render=True
 for label,(facing,target) in camera_targets.items():
  tt.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
  direction=Vector((0,math.cos(math.radians(10)),-math.sin(math.radians(10))))
  gk.aim_camera(cam,Vector(target),direction,1.03)
  path=frames/f'{version}_{label}.png';gk.render_png(cam,path,(800,800))
  views.append({'image':str(path.relative_to(R)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
   'version':version,'facing':facing,'target_m':target,'ortho_m':1.03,'elevation_deg':10})
  print('## comparison',version,label,flush=True)
assert hashlib.sha256(final.read_bytes()).hexdigest()==record['sha256']
assert hashlib.sha256(bad.read_bytes()).hexdigest()==record['contract']['source_sha256']
(OUT/'media_receipt.json').write_text(json.dumps({'scene_sha256':record['sha256'],'render':'Cycles, 16 samples, 800x800; hoplite-b lights',
 'temporarily_hidden':['shield','native cloak'],'views':views},indent=2))
print('## matched comparison complete',flush=True)
