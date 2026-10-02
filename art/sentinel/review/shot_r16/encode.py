"""Encode composited review PNGs through Blender's bundled FFmpeg, no 3D re-render."""
import bpy,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
view=sys.argv[sys.argv.index('--')+1]
data=json.loads((HERE/'encoding.json').read_text())[view]
scene=bpy.context.scene
scene.sequence_editor_create()
strips=scene.sequence_editor.strips
strip=strips.new_image('Review update frames',data['paths'][0],channel=1,frame_start=1)
for p in data['paths'][1:]:strip.elements.append(Path(p).name)
strip.frame_final_duration=len(data['paths'])
scene.frame_start=1;scene.frame_end=data['frames']
scene.render.fps=data['fps'];scene.render.fps_base=1
scene.render.resolution_x,scene.render.resolution_y=data['size'];scene.render.resolution_percentage=100
scene.render.image_settings.file_format='FFMPEG'
scene.render.ffmpeg.format='MPEG4';scene.render.ffmpeg.codec='H264'
scene.render.ffmpeg.constant_rate_factor='HIGH';scene.render.ffmpeg.ffmpeg_preset='GOOD'
scene.render.filepath=data['output'];scene.render.use_sequencer=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.view_settings.exposure=0;scene.view_settings.gamma=1
bpy.ops.render.render(animation=True)
print('## Encoded',data['output'],flush=True)
