"""Native VSE H264 exact30fps, two complete3-second cycles."""
import bpy,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_alert_natural_guard_r4';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();r=json.loads((O/'manifest_c.json').read_text());media=json.loads((O/'media_receipt_c.json').read_text());records={};assert sha(O/r['candidate'])==r['candidate_sha256']
for view in ['game','quarter','side']:
 files=sorted((O/'video_inputs_c'/view).glob('*.png'));assert len(files)==90
 for p in files:assert sha(p)==media[view]['video_input_hashes'][p.name]
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;ed=sc.sequence_editor_create();strip=ed.strips.new_image(view,str(files[0]),channel=1,frame_start=1)
 for p in files[1:]+files:strip.elements.append(p.name)
 strip.frame_final_duration=180;sc.frame_start=1;sc.frame_end=180;sc.render.fps=30;sc.render.fps_base=1;sc.render.resolution_x=420;sc.render.resolution_y=480;sc.render.resolution_percentage=100;sc.render.use_sequencer=True;sc.render.use_compositing=False;sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1;sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264';sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD';sc.render.ffmpeg.audio_codec='NONE';p=O/f'alert_{view}_c.mp4';assert not p.exists();sc.render.filepath=str(p);bpy.ops.render.render(animation=True);clip=bpy.data.movieclips.load(str(p));assert clip.frame_duration==180 and tuple(clip.size)==(420,480);records[view]={'candidate_sha256':r['candidate_sha256'],'file':p.name,'sha256':sha(p),'fps':30,'frames':180,'size':list(clip.size),'seconds':6,'cycle_repetitions':2,'unique_native_frames':90,'probe_limit':'Frame count/dimensions reopened through native MovieClip;fps established by exact VSE settings.'};(O/'video_receipt_c.json').write_text(json.dumps(records,indent=2)+'\n')
print('ALERT_MP4S_READY',flush=True)
