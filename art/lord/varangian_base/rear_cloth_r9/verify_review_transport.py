"""Decode a review MP4 at first/middle/last frames; never alter art or a scene.

Run headlessly with args: movie_path fresh_output_directory.
"""
import bpy
import json
import sys
from pathlib import Path

movie = Path(sys.argv[-2])
out = Path(sys.argv[-1])
assert movie.is_file() and not out.exists()
out.mkdir(parents=True)
receipt = json.loads(movie.with_suffix('.json').read_text())
scene = bpy.data.scenes.new('Review transport decode only')
scene.sequence_editor_create()
strips = getattr(scene.sequence_editor, 'strips', None)
if strips is None:
    strips = scene.sequence_editor.sequences
clip = strips.new_movie('Review transport', str(movie), channel=1, frame_start=1)
assert clip.frame_duration == receipt['frames'], (clip.frame_duration, receipt)
assert abs(clip.fps - receipt['fps']) < 0.001, (clip.fps, receipt)
scene.render.fps = receipt['fps']
scene.render.resolution_x, scene.render.resolution_y = receipt['dimensions']
scene.render.resolution_percentage = 100
scene.render.use_sequencer = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1
decoded = []
for frame in (1, 91, 181):
    scene.frame_set(frame)
    path = out / f'decoded_{frame:03d}.png'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    assert path.is_file()
    decoded.append(dict(video_frame=frame, native_frame=frame + 119, image=str(path)))
(out / 'decode.json').write_text(json.dumps(dict(movie=str(movie), fps=clip.fps,
    frames=clip.frame_duration, samples=decoded,
    source_directory=receipt['source_directory'],
    scope='Decoded transport metadata and three frames only; not animation approval.'), indent=2))
print('## Review decode', movie.name, clip.fps, clip.frame_duration, flush=True)
