"""Blender-native H264 with exact ordered30fps samples; no interpolation."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
x=json.loads((S/'manifest.json').read_text());inputs=json.loads((S/'media_inputs.json').read_text())
assert x['candidate_sha256']==inputs['candidate_sha256']==sha(x['candidate'])
videos={}
for view,hashes in inputs['rgb_inputs'].items():
    files=[M/'rgb'/view/f'{f:03}.png' for f in range(145)]
    assert all(sha(p)==hashes[p.name] for p in files)
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
    editor=sc.sequence_editor_create();strip=editor.strips.new_image(view,str(files[0]),channel=1,frame_start=1)
    for p in files[1:]:strip.elements.append(p.name)
    strip.frame_final_duration=145;sc.frame_start=1;sc.frame_end=145;sc.render.fps=30;sc.render.fps_base=1
    sc.render.resolution_x=sc.render.resolution_y=320;sc.render.resolution_percentage=100
    sc.render.use_sequencer=True;sc.render.use_compositing=False
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
    sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264'
    sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD';sc.render.ffmpeg.audio_codec='NONE'
    p=M/f'axe_climb_{view}.mp4';assert not p.exists();sc.render.filepath=str(p);bpy.ops.render.render(animation=True)
    clip=bpy.data.movieclips.load(str(p));assert clip.frame_duration==145 and tuple(clip.size)==(320,320)
    videos[view]=dict(path=str(p),sha256=sha(p),candidate_sha256=x['candidate_sha256'],frames=145,fps=30,seconds=145/30,resolution=[320,320])
    print('NATIVE_CLIP_READY',view,flush=True)
record('video_receipt.json',videos)
