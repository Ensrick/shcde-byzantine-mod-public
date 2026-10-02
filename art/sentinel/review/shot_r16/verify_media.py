"""Read actual encoded movie metadata with Blender's bundled decoder."""
import bpy,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
result={}
for view in ('close','game'):
    path=HERE/f'sentinel_shoot_{view}_r16.mp4'
    movie=bpy.data.movieclips.load(str(path))
    result[view]={'frames':movie.frame_duration,'fps':movie.fps,'size':list(movie.size)}
    assert movie.frame_duration==129 and abs(movie.fps-40)<.01
    assert list(movie.size)==json.loads((HERE/'encoding.json').read_text())[view]['size']
(HERE/'media_check.json').write_text(json.dumps(result,indent=2)+'\n')
print('## Actual encoded movies',result,flush=True)
