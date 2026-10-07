"""Agent-only Workbench leg close-ups (front, side) at chosen frames."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];bpy.ops.wm.open_mainfile(filepath=a[0]);sc=bpy.context.scene;out=Path(a[1]);out.mkdir(parents=True,exist_ok=True)
sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.render.film_transparent=False
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);cam.data.type='ORTHO';cam.data.ortho_scale=1.2;sc.camera=cam;sc.render.resolution_x=360;sc.render.resolution_y=320;turn=bpy.data.objects['Shared_Humanoid_Height']
for f in [int(x) for x in a[2].split(',')]:
 sc.frame_set(f)
 for n,face in [('front',3),('side',1)]:
  turn.rotation_euler.z=math.radians((3-face)*45);focus=Vector((0,0,.42));cam.location=focus+Vector((0,-6,.4));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update();sc.render.filepath=str(out/f'{n}_{f:03d}.png');bpy.ops.render.render(write_still=True)
