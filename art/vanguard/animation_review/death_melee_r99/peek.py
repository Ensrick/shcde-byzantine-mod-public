"""Diagnostic Workbench look (review only): args after --: output folder, azimuth degrees, then frames."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:];out=Path(args[0]);out.mkdir(parents=True,exist_ok=True);az=math.radians(float(args[1]));frames=[float(a) for a in args[2:]]
scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL'
scene.render.resolution_x=scene.render.resolution_y=420
cam=bpy.data.objects.new('peek cam',bpy.data.cameras.new('peek cam'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.6
rig=bpy.data.objects['Vanguard_R73_Original_Motion_Review_Rig']
for f in frames:
    scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    c=rig.matrix_world@rig.pose.bones['pelvis'].head;c.z=.6;off=Vector((math.sin(az),-math.cos(az),.45))*6
    cam.location=c+off;cam.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(out/f'peek_{f:05.1f}.png');bpy.ops.render.render(write_still=True)
