"""Agent-only Workbench preview (not review media): side, front and quarter views at chosen frames."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:];scene_path=args[0];out=Path(args[1]);frames=[int(x) for x in args[2].split(',')];hide=args[3].split('|') if len(args)>3 and args[3] else []
bpy.ops.wm.open_mainfile(filepath=scene_path);sc=bpy.context.scene;out.mkdir(parents=True,exist_ok=True)
for n in hide:
 if n in bpy.data.objects:bpy.data.objects[n].hide_render=True
sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.render.film_transparent=False
cam=bpy.data.objects.new('Preview cam',bpy.data.cameras.new('Preview cam'));sc.collection.objects.link(cam);cam.data.type='ORTHO';cam.data.ortho_scale=2.3;sc.camera=cam
sc.render.resolution_x=360;sc.render.resolution_y=400;turn=bpy.data.objects['Shared_Humanoid_Height']
for f in frames:
 sc.frame_set(f)
 for name,facing,elev in [('side',1,8),('front',3,8),('quarter',2,25)]:
  turn.rotation_euler.z=math.radians((3-facing)*45);focus=Vector((0,0,.95));a=math.radians(elev);cam.location=focus+Vector((0,-6*math.cos(a),6*math.sin(a)));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
  sc.render.filepath=str(out/f'{name}_{f:03d}.png');bpy.ops.render.render(write_still=True)
print('PREVIEW_DONE',flush=True)
