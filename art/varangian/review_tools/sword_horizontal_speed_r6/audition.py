"""Quick pacing audition from preserved R5 pixels; old cloth is replayed, not rebaked."""
import bpy,hashlib,json
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4]
OLD=ROOT/'art/varangian/review/sword_horizontal_speed_r5'
OUT=ROOT/'art/varangian/review/sword_horizontal_speed_r6'
r=json.loads((OLD/'manifest.json').read_text())
assert hashlib.sha256((OLD/r['candidate']).read_bytes()).hexdigest()==r['candidate_sha256']
files=sorted((OLD/'video_frames/quarter').glob('*.png'));assert len(files)==91
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;ed=sc.sequence_editor_create()
strip=ed.strips.new_image('Timing audition',str(files[0]),channel=1,frame_start=1)
for p in files[1:]:strip.elements.append(p.name)
strip.frame_final_duration=91;sc.frame_start=1;sc.frame_end=91
sc.render.fps=60;sc.render.fps_base=1;sc.render.resolution_x=320;sc.render.resolution_y=320;sc.render.resolution_percentage=100
sc.render.use_sequencer=True;sc.render.use_compositing=False
sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264'
sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD';sc.render.ffmpeg.audio_codec='NONE'
sc.render.filepath=str(OUT/'varangian_horizontal_speed_audition_r6.mp4')
bpy.ops.render.render(animation=True)
(OUT/'audition_receipt.json').write_text(json.dumps({'state':'TIMING_AUDITION_ONLY','source_candidate_sha256':r['candidate_sha256'],'frames':91,'fps':60,'duration_seconds':91/60,'cloth':'Previous R5 rendered motion replayed2.0x; fresh R6 physics is not represented.'},indent=2))
