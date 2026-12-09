"""Encode the original motion duration at 30 fps from the every-other-frame previews."""
from pathlib import Path
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *

source = read(WORK/'media_inputs.json')
assert source['candidate_sha256']==sha(CANDIDATE)
videos={}
for view,data in source['views'].items():
    frames=[MEDIA/'rgb'/view/f'{i:03d}.png' for i in range(82)]
    assert all(sha(p)==data['files'][p.name] for p in frames)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    editor=scene.sequence_editor_create()
    strip=editor.strips.new_image(view,str(frames[0]),channel=1,frame_start=1)
    for path in [p for frame in frames for p in (frame,frame)][1:-1]:
        strip.elements.append(path.name)
    strip.frame_final_duration=163
    scene.frame_start,scene.frame_end=1,163
    scene.render.fps=30
    scene.render.resolution_x=scene.render.resolution_y=400
    scene.render.resolution_percentage=100
    scene.render.use_sequencer=True
    scene.render.use_compositing=False
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0
    scene.view_settings.gamma=1
    scene.render.image_settings.file_format='FFMPEG'
    scene.render.ffmpeg.format='MPEG4'
    scene.render.ffmpeg.codec='H264'
    scene.render.ffmpeg.constant_rate_factor='HIGH'
    scene.render.ffmpeg.audio_codec='NONE'
    path=MEDIA/f'melee_fall_{view}.mp4'
    assert not path.exists()
    scene.render.filepath=str(path)
    bpy.ops.render.render(animation=True)
    clip=bpy.data.movieclips.load(str(path))
    assert clip.frame_duration==163 and tuple(clip.size)==(400,400)
    videos[view]=dict(path=str(path),sha256=sha(path),frames=163,unique_images=82,fps=30,seconds=163/30)
write('video_receipt.json',dict(candidate_sha256=source['candidate_sha256'],videos=videos))
