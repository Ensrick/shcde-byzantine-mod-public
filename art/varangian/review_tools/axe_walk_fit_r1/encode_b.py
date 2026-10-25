import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
x=json.loads((S/'manifest_b.json').read_text());r=json.loads((S/'media_inputs_b.json').read_text());assert x['candidate_sha256']==r['candidate_sha256'];videos={}
for view,hashes in r['inputs'].items():
    files=[M/'rgb_b'/view/f'{f:03}.png' for f in range(60)]*3
    assert all(sha(p)==hashes[p.name] for p in files)
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;ed=sc.sequence_editor_create();strip=ed.strips.new_image(view,str(files[0]),channel=1,frame_start=1)
    for p in files[1:]:strip.elements.append(p.name)
    strip.frame_final_duration=180;sc.frame_start=1;sc.frame_end=180;sc.render.fps=30;sc.render.fps_base=1;sc.render.resolution_x=320;sc.render.resolution_y=384;sc.render.resolution_percentage=100;sc.render.use_sequencer=True;sc.render.use_compositing=False
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1;sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264';sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD';sc.render.ffmpeg.audio_codec='NONE'
    p=M/f'axe_walk_{view}.mp4';assert not p.exists();sc.render.filepath=str(p);bpy.ops.render.render(animation=True);clip=bpy.data.movieclips.load(str(p));assert clip.frame_duration==180 and tuple(clip.size)==(320,384)
    videos[view]=dict(path=str(p),sha256=sha(p),candidate_sha256=x['candidate_sha256'],frames=180,fps=30,seconds=6,unique_native_frames=60,loop_repetitions=3,resolution=[320,384]);print('AXE_WALK_VIDEO',view,flush=True)
record('video_receipt_b.json',videos)
