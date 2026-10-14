import bpy,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_sword_celebrate_r1';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt.json').read_text());media=json.loads((O/'media_receipt.json').read_text());records={};assert sha(O/b['candidate'])==b['candidate_sha256']
for view in ['game','quarter','side']:
 files=sorted((O/'video_inputs'/view).glob('*.png'));assert len(files)==131
 for p in files:assert sha(p)==media[view]['video_input_hashes'][p.name]
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;ed=sc.sequence_editor_create();strip=ed.strips.new_image(view,str(files[0]),channel=1,frame_start=1)
 for p in files[1:]+files:strip.elements.append(p.name)
 strip.frame_final_duration=262;sc.frame_start=1;sc.frame_end=262;sc.render.fps=30;sc.render.fps_base=1;sc.render.resolution_x=320;sc.render.resolution_y=384;sc.render.resolution_percentage=100;sc.render.use_sequencer=True;sc.render.use_compositing=False;sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1;sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264';sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD';sc.render.ffmpeg.audio_codec='NONE';p=O/f'celebrate_{view}.mp4';assert not p.exists();sc.render.filepath=str(p);bpy.ops.render.render(animation=True);clip=bpy.data.movieclips.load(str(p));assert clip.frame_duration==262 and tuple(clip.size)==(320,384);records[view]={'candidate_sha256':b['candidate_sha256'],'file':p.name,'sha256':sha(p),'fps':30,'frames':262,'size':list(clip.size),'seconds':262/30,'cycle_repetitions':2,'unique_native_frames':131};(O/'video_receipt.json').write_text(json.dumps(records,indent=2))
print('SOURCE_REPLAY_MP4_READY')
