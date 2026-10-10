"""Pinned reviewed native RGB frames, exact30fps VSE encoding."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
records={}
for view in ('game','quarter','side'):
 files=sorted((OUT/'video_frames'/view).glob('*.png'));assert len(files)==163
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;ed=sc.sequence_editor_create();strips=ed.strips
 strip=strips.new_image(view,str(files[0]),channel=1,frame_start=1)
 for p in files[1:]:strip.elements.append(p.name)
 strip.frame_final_duration=163;sc.frame_start=1;sc.frame_end=163;sc.render.fps=30;sc.render.fps_base=1
 sc.render.resolution_x=sc.render.resolution_y=400;sc.render.resolution_percentage=100;sc.render.use_sequencer=True;sc.render.use_compositing=False
 sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
 sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264';sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD';sc.render.ffmpeg.audio_codec='NONE'
 p=OUT/f'varangian_sword_melee_{view}_joined_cloak_{REV}.mp4';assert not p.exists();sc.render.filepath=str(p);bpy.ops.render.render(animation=True);assert p.stat().st_size>1000
 records[view]={'candidate_sha256':r['candidate_sha256'],'file':p.name,'video_sha256':sha(p),'frames':163,'fps':30,'duration_seconds':163/30}
record('video_receipt.json',records)
