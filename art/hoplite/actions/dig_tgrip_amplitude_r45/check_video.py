"""Decode encoded native montage for dimensions/timing and root visual review."""
import json,hashlib
from pathlib import Path
import bpy
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out';video=OUT/'motion_4view.mp4'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;editor=scene.sequence_editor_create();collection=editor.strips if hasattr(editor,'strips') else editor.sequences
strip=collection.new_movie('EncodedReview',str(video),channel=1,frame_start=1)
assert strip.frame_final_duration==72,strip.frame_final_duration
scene.render.resolution_x=960;scene.render.resolution_y=1008;scene.render.resolution_percentage=100;scene.render.fps=15;scene.render.image_settings.file_format='PNG';scene.render.threads_mode='FIXED';scene.render.threads=2;scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
frames=[]
for f in (1,25,49,72):
 p=OUT/f'decoded_video_{f:03}.png';scene.frame_set(f);scene.render.filepath=str(p);bpy.ops.render.render(write_still=True);frames.append({'video_frame':f,'native_frame':1+(f-1)*4,'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)})
receipt={'schema':'hoplite_r45_encoded_native_preview/1','passed':True,'video':video.relative_to(ROOT).as_posix(),'sha256':sha(video),'bytes':video.stat().st_size,'frames':72,'fps':15,'duration_s':4.8,'size':[960,1008],'decoded_frames':frames,'encode_helper':'art/reference_workflow/renderer/encode_video.py','encode_helper_sha256':sha(ROOT/'art/reference_workflow/renderer/encode_video.py'),'inputs':[{ 'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted((OUT/'video_frames').glob('*.png'))]}
(OUT/'video_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');print('VIDEO_CHECK_PASS',len(frames),receipt['bytes'],flush=True)
