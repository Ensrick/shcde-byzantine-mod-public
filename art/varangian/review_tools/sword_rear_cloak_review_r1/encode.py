"""Exact30fps native back-view video, two complete cycles."""
import bpy,json,hashlib,time
from pathlib import Path
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_rear_cloak_review_r1'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
r=json.loads((O/'package_receipt.json').read_text());files=sorted((O/'video_frames').glob('*.png'));assert len(files)==84
for p in files:assert sha(p)==r['flattened_frame_hashes'][p.name]
start=time.monotonic();bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;ed=sc.sequence_editor_create();strip=ed.strips.new_image('rear',str(files[0]),channel=1,frame_start=1)
for p in files[1:]+files:strip.elements.append(p.name)
strip.frame_final_duration=168;sc.frame_start=1;sc.frame_end=168;sc.render.fps=30;sc.render.fps_base=1;sc.render.resolution_x=420;sc.render.resolution_y=480;sc.render.resolution_percentage=100;sc.render.use_sequencer=True;sc.render.use_compositing=False;sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1;sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264';sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD';sc.render.ffmpeg.audio_codec='NONE';p=O/'sword_rear.mp4';assert not p.exists();sc.render.filepath=str(p);bpy.ops.render.render(animation=True);assert p.stat().st_size>1000;clip=bpy.data.movieclips.load(str(p));assert clip.frame_duration==168 and tuple(clip.size)==(420,480)
(O/'video_receipt.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'video':p.name,'sha256':sha(p),'bytes':p.stat().st_size,'fps':30,'encoded_frames':168,'duration_seconds':5.6,'unique_native_frames':84,'cycle_repetitions':2,'encode_seconds':time.monotonic()-start,'probe_limit':'Native MovieClip verifies frame count/dimensions; fps from exact VSE settings.'},indent=2)+'\n');print('REAR_VIDEO_READY',flush=True)
