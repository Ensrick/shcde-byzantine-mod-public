import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
p=read('fit_receipt.json');m=read('media_receipt.json');assert len(m)==6 and sha(O/p['candidate'])==p['candidate_sha256'];records={}
for name,x in m.items():
 folder=O/'video_inputs'/name;files=sorted(folder.glob('*.png'));assert len(files)==163
 for f in files:assert sha(f)==x['video_inputs'][f.name]
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;ed=sc.sequence_editor_create();strip=ed.strips.new_image(name,str(files[0]),channel=1,frame_start=1)
 for f in files[1:]:strip.elements.append(f.name)
 strip.frame_final_duration=163;sc.frame_start=1;sc.frame_end=163;sc.render.fps=30;sc.render.fps_base=1;sc.render.resolution_x=320;sc.render.resolution_y=320;sc.render.resolution_percentage=100;sc.render.use_sequencer=True;sc.render.use_compositing=False;sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1;sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264';sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD';sc.render.ffmpeg.audio_codec='NONE';path=O/(name.replace('/','_')+'.mp4');assert not path.exists();sc.render.filepath=str(path);bpy.ops.render.render(animation=True);clip=bpy.data.movieclips.load(str(path));assert clip.frame_duration==163 and tuple(clip.size)==(320,320);records[name]={'candidate_sha256':p['candidate_sha256'],'file':path.name,'sha256':sha(path),'fps':30,'frames':163,'size':list(clip.size),'seconds':163/30,'native_order':True};write('video_receipt.json',records)
print('SIX_NATIVE_DEATH_VIDEOS_READY',flush=True)
