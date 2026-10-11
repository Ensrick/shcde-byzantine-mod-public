"""Native exact30fps, two repetitions of the complete3.2sec cycle."""
import bpy,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_weighted_shield_idle_r4'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
r=json.loads((O/'manifest_a.json').read_text());media=json.loads((O/'media_receipt_a.json').read_text());records={};assert sha(O/r['candidate'])==r['candidate_sha256']
for view in ['game','quarter','side']:
 files=sorted((O/'video_frames_a'/view).glob('*.png'));assert len(files)==96
 for p in files:assert sha(p)==media[view]['flattened_frame_hashes'][p.name]
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;ed=sc.sequence_editor_create();strip=ed.strips.new_image(view,str(files[0]),channel=1,frame_start=1)
 for p in files[1:]+files:strip.elements.append(p.name)
 strip.frame_final_duration=192;sc.frame_start=1;sc.frame_end=192;sc.render.fps=30;sc.render.fps_base=1;sc.render.resolution_x=420;sc.render.resolution_y=480;sc.render.resolution_percentage=100;sc.render.use_sequencer=True;sc.render.use_compositing=False;sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1;sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264';sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD';sc.render.ffmpeg.audio_codec='NONE';path=O/f'shield_{view}_a.mp4';assert not path.exists();sc.render.filepath=str(path);bpy.ops.render.render(animation=True);assert path.stat().st_size>1000;clip=bpy.data.movieclips.load(str(path));assert clip.frame_duration==192 and tuple(clip.size)==(420,480);records[view]={'candidate_sha256':r['candidate_sha256'],'video':path.name,'sha256':sha(path),'fps':30,'encoded_frames':192,'duration_seconds':6.4,'unique_native_frames':96,'cycle_repetitions':2,'native_movieclip_probe':{'frame_duration':clip.frame_duration,'size':list(clip.size)},'probe_limit':'Native MovieClip verifies count/dimensions; fps comes from VSE exact encoding settings.'};(O/'video_receipt_a.json').write_text(json.dumps(records,indent=2)+'\n')
print('SHIELD_NATIVE_VIDEOS_READY',flush=True)
