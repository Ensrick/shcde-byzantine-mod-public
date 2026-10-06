"""Extract frames from a CMU session video with Blender's built-in ffmpeg (no system ffmpeg here).

Usage: blender -b --factory-startup --python extract_video_frames.py -- VIDEO OUTDIR STEP
"""
import bpy, sys
from pathlib import Path

argv = sys.argv[sys.argv.index('--') + 1:]
video, out, step = Path(argv[0]), Path(argv[1]), int(argv[2])
out.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
scene.sequence_editor_create()
strip = scene.sequence_editor.sequences.new_movie('clip', str(video), channel=1, frame_start=1)
n = strip.frame_final_duration
scene.frame_start, scene.frame_end = 1, n
scene.render.resolution_x, scene.render.resolution_y = strip.elements[0].orig_width or 320, strip.elements[0].orig_height or 240
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
fps = strip.fps if hasattr(strip, 'fps') else 30
for f in range(1, n + 1, step):
    scene.frame_set(f)
    scene.render.filepath = str(out / f'f{f:04d}.png')
    bpy.ops.render.render(write_still=True)
print('FRAMES', n, 'fps', fps, flush=True)
