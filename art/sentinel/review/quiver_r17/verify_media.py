"""Verify the actual videos using Blender's bundled decoder."""
import bpy, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
encoding = json.loads((HERE / 'encoding.json').read_text())
result = {}
for view, spec in encoding.items():
    movie = bpy.data.movieclips.load(spec['output'])
    result[view] = {'frames': movie.frame_duration, 'fps': movie.fps, 'size': list(movie.size)}
    assert movie.frame_duration == spec['frames'] and abs(movie.fps - spec['fps']) < .01
    assert list(movie.size) == spec['size']
(HERE / 'media_check.json').write_text(json.dumps(result, indent=2) + '\n')
print('## Actual encoded movies', result, flush=True)
