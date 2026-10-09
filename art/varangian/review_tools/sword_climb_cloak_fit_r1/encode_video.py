"""Encode the complete reviewed frame banks at exact native30fps with Blender VSE."""
import bpy, hashlib, json, struct
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import ROOT,OUT,ACTION
r=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));count=r['frames'][1]+1
assert hashlib.sha256((OUT/r['candidate']).read_bytes()).hexdigest()==r['candidate_sha256']
records={}
for view in ('quarter','side','game'):
    files=sorted((OUT/'video_frames'/view).glob('*.png'));assert len(files)==count
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;ed=sc.sequence_editor_create()
    strips=ed.strips if hasattr(ed,'strips') else ed.sequences
    strip=strips.new_image(view,str(files[0]),channel=1,frame_start=1)
    for p in files[1:]:strip.elements.append(p.name)
    strip.frame_final_duration=count
    sc.frame_start=1;sc.frame_end=count
    sc.render.fps=30;sc.render.fps_base=1
    sc.render.resolution_x=400;sc.render.resolution_y=400;sc.render.resolution_percentage=100
    sc.render.use_sequencer=True;sc.render.use_compositing=False
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
    sc.render.image_settings.file_format='FFMPEG'
    sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264'
    sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD'
    sc.render.ffmpeg.audio_codec='NONE'
    output=OUT/f'varangian_sword_{ACTION}_{view}_cloak_fit_r1.mp4';sc.render.filepath=str(output)
    bpy.ops.render.render(animation=True)
    assert output.exists() and output.stat().st_size>1000
    records[view]={'candidate_sha256':r['candidate_sha256'],'video_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'frames':count,'fps':30,'duration_seconds':count/30,'file':output.name,'method':'Native Blender VSE encodes all reviewed RGB frame samples; no optical flow or interpolated frames.'}
    print('VIDEO_READY',view,flush=True)
(OUT/'video_receipt.json').write_text(json.dumps(records,indent=2))
