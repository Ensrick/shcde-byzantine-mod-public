"""Agent check: a few production-path leg close-ups of any scene, for before/after comparison."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];ART=Path(a[0]);scene=a[1];out=Path(a[2]);frames=[int(x) for x in a[3].split(',')]
sys.path[:0]=[str(ART/'varangian/composite_review'),str(ART/'tools')];import render as comp
bpy.ops.wm.open_mainfile(filepath=scene);comp.setup_camera(360,12);sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);turn=bpy.data.objects['Shared_Humanoid_Height'];out.mkdir(parents=True,exist_ok=True)
for f in frames:
 sc.frame_set(f)
 for n,face,ortho in [('legs_front',3,1.25),('legs_side',1,1.35)]:
  turn.rotation_euler.z=math.radians((3-face)*45);focus=Vector((0,0,.42));e=math.radians(6);sc.camera.location=focus+Vector((0,-6*math.cos(e),6*math.sin(e)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.render.resolution_x=480;sc.render.resolution_y=420;sc.camera.data.ortho_scale=ortho;bpy.context.view_layer.update();comp.shot(out/f'{n}_{f:03d}.png')
