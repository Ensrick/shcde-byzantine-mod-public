"""Encode exact PNG review frames with Blender's bundled H264 encoder."""
import bpy,sys,json
from pathlib import Path
root=Path(sys.argv[-1]);out=root/'packaged';out.mkdir(exist_ok=True)
for view in ['quarter','side']:
 paths=sorted((root/view).glob('frame_*.png'));assert len(paths)==61
 scene=bpy.data.scenes.new('R19 exact video '+view);scene.sequence_editor_create();strip=scene.sequence_editor.strips.new_image('Exact rendered samples',str(paths[0]),channel=1,frame_start=1)
 for path in paths[1:]:strip.elements.append(path.name)
 first=bpy.data.images.load(str(paths[0]));width,height=first.size;bpy.data.images.remove(first)
 scene.frame_start=1;scene.frame_end=61;scene.render.fps=30;scene.render.fps_base=1;scene.render.resolution_x,scene.render.resolution_y=width,height;scene.render.resolution_percentage=100;scene.render.use_sequencer=True;scene.render.threads=2;scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.view_settings.exposure=0;scene.view_settings.gamma=1
 scene.render.image_settings.file_format='FFMPEG';scene.render.ffmpeg.format='MPEG4';scene.render.ffmpeg.codec='H264';scene.render.ffmpeg.constant_rate_factor='HIGH';scene.render.ffmpeg.ffmpeg_preset='GOOD';scene.render.filepath=str(out/f'Lord_Walk_R19_{view}.mp4')
 bpy.context.window.scene=scene;bpy.ops.render.render(animation=True,scene=scene.name)
 print('## R19 exact review video',scene.render.filepath,flush=True)
