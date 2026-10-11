"""Use the installed native encoder and verify its complete decoded sequence."""
import hashlib
import json
import sys
from pathlib import Path

import bpy

job_path = Path(sys.argv[sys.argv.index('--')+1])
source = Path(__file__).resolve().parents[2] / 'reference_workflow/renderer/encode_video.py'
code = source.read_text()
assert code.count("constant_rate_factor = 'MEDIUM'") == 1
code = code.replace("constant_rate_factor = 'MEDIUM'", "constant_rate_factor = 'HIGH'")
exec(compile(code, str(source), 'exec'), dict(__file__=str(source), __name__='r22_native_encoder'))
records = []
for job in json.loads(job_path.read_text()):
    path = Path(job['output'])
    files = sorted(Path(job['frames']).glob('*.png'))
    clip = bpy.data.movieclips.load(str(path))
    assert clip.frame_duration == len(files), 'Encoded frame coverage'
    assert list(clip.size) == job['size'], 'Encoded dimensions'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    editor = scene.sequence_editor_create()
    movie = editor.strips.new_movie('R22 decode inspection', str(path), channel=1, frame_start=1)
    assert movie.frame_final_duration == len(files)
    scene.render.resolution_x, scene.render.resolution_y = job['size']
    scene.render.resolution_percentage = 100
    scene.render.use_sequencer = True
    scene.render.use_compositing = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    decoded = path.parent / 'decoded'
    decoded.mkdir(exist_ok=False)
    for index in range(len(files)):
        scene.frame_set(index+1)
        scene.render.filepath = str(decoded / f'frame_{index:03d}.png')
        bpy.ops.render.render(write_still=True)
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    records.append(dict(video=path.name, sha256=digest, bytes=path.stat().st_size,
                        encoded_frames=len(files), dimensions=job['size'], fps=job['fps'],
                        duration_seconds=len(files)/job['fps'], decoded_frames=len(files),
                        limitation='Native frame/dimension probe and complete decode; lossy H264, not pixel-exact transport.'))
(job_path.parent / 'video.json').write_text(json.dumps(records, indent=2)+'\n')
print('NATIVE MP4 FULL SEQUENCE DECODED', records)
