"""Encode exact rendered native-frame images with Blender's bundled FFmpeg.

Review transport only: no new poses, optical interpolation or scene saves.
argv: montage_directory output_mp4
"""
import bpy, sys, json
from pathlib import Path
folder=Path(sys.argv[-2]); output=Path(sys.argv[-1])
assert not output.exists()
frames=sorted(folder.glob('frame_*.png'));assert len(frames)==181
assert [p.name for p in frames]==[f'frame_{f:03d}.png' for f in range(120,301)]
sc=bpy.data.scenes.new('Exact native60 review video');sc.sequence_editor_create()
strips=getattr(sc.sequence_editor,'strips',None)
if strips is None: strips=sc.sequence_editor.sequences
strip=strips.new_image('181 exact native frames',str(frames[0]),channel=1,frame_start=1)
for p in frames[1:]: strip.elements.append(p.name)
sc.frame_start=1;sc.frame_end=181;sc.render.fps=60;sc.render.fps_base=1
size=bpy.data.images.load(str(frames[0])).size[:]
sc.render.resolution_x=size[0];sc.render.resolution_y=size[1];sc.render.resolution_percentage=100
sc.render.use_sequencer=True;sc.render.use_file_extension=True
sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264'
sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD';sc.render.filepath=str(output)
bpy.ops.render.render(animation=True,scene=sc.name)
assert output.exists() and output.stat().st_size>10000
output.with_suffix('.json').write_text(json.dumps(dict(fps=60,frames=181,source_frames=[120,300],dimensions=size,source_directory=str(folder),duration_seconds=181/60,scope='Exact rendered native frames, constant 60fps. No generated intermediate poses or modified simulation output.'),indent=2))
print('## Exact native60 video',output,flush=True)
