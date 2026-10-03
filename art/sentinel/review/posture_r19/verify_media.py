"""Read the encoded movies through Blender's native FFmpeg reader."""
import bpy,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
records=json.loads((HERE/'media_audit.json').read_text())
for view in records:
    path=HERE/f'sentinel_posture_shoot_{view}_r19.mp4'
    clip=bpy.data.movieclips.load(str(path))
    assert clip.frame_duration==129 and abs(clip.fps-40)<.001,(view,clip.frame_duration,clip.fps)
    records[view]['mp4']={'ffmpeg_reader_frames':clip.frame_duration,'fps':clip.fps,'size':list(clip.size),'bytes':path.stat().st_size}
(HERE/'media_audit.json').write_text(json.dumps(records,indent=2)+'\n')
print('## all movies read at 129 frames / 40 fps',flush=True)
