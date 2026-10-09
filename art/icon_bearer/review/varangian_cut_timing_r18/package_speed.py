"""90% whole-clip review option. Frame pixels and native R17 scene stay unchanged."""
import hashlib,json,subprocess
from pathlib import Path
from PIL import Image
import imageio_ffmpeg

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'varangian_cut_response_r12'
BASELINE_COMMIT='bdaf7c9655eff43a811c5d356af358a039bd6bc8'
SCENE_SHA='e455d2df4550d7d8b6bb1f5cf76e0a2a27aacfceeb3b4d05c46903b89a5a8218'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source_current=json.loads((SOURCE/'CURRENT.json').read_text())
source_media=json.loads((SOURCE/'media/media_receipt.json').read_text())
assert source_current['candidate_sha256']==source_media['candidate_sha256']==SCENE_SHA
assert sha(source_current['candidate_file'])==SCENE_SHA
path=SOURCE/'media/icon_bearer_cloth_response.gif'
assert sha(path)==source_media['files'][path.name]['sha256']
phases=source_media['source_frames'];assert len(phases)==38
original_source_fps=30;rate=.9;target_source_fps=original_source_fps*rate
out=HERE/'media';out.mkdir(exist_ok=True)
gif=out/'icon_bearer_90_percent.gif';video=out/'icon_bearer_90_percent.mp4'
assert not gif.exists() and not video.exists(),'Preserve each published speed option'

with Image.open(path) as src:
    assert src.n_frames==38 and src.mode=='P'
    palette=src.getpalette();frames=[];pixels=[];old_duration=[]
    lookup={bytes(palette[i*3:i*3+3]):i for i in range(len(palette)//3)}
    for i in range(src.n_frames):
        src.seek(i);rgb=src.convert('RGB');raw=rgb.tobytes();pixels.append(raw)
        # Exact lookup, not nearest-color quantization: the latter changed
        # some source palette colors even when the source already used them.
        indices=bytes(lookup[raw[j:j+3]] for j in range(0,len(raw),3))
        indexed=Image.frombytes('P',rgb.size,indices);indexed.putpalette(palette)
        frames.append(indexed)
        old_duration.append(src.info['duration'])
durations=[round((phases[i+1]-phases[0])/target_source_fps*100)*10-round((f-phases[0])/target_source_fps*100)*10 if i+1<len(phases) else 10 for i,f in enumerate(phases)]
assert min(durations)>=10
frames[0].save(gif,save_all=True,append_images=frames[1:],loop=0,duration=durations,disposal=2,optimize=False)
verified=[]
with Image.open(gif) as changed:
    assert changed.n_frames==len(phases)
    for i in range(changed.n_frames):
        changed.seek(i);raw=changed.convert('RGB').tobytes()
        assert raw==pixels[i],('Source pixels changed',i)
        assert changed.info['duration']==durations[i]
        verified.append(hashlib.sha256(raw).hexdigest())
assert gif.stat().st_size<5_000_000

fps=90;width,height=frames[0].size
p=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-r',str(fps),'-i','-','-an','-c:v','libx264','-threads','2','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
for i,phase in enumerate(phases):
    start=round((phase-phases[0])/target_source_fps*fps)
    end=round((phases[i+1]-phases[0])/target_source_fps*fps) if i+1<len(phases) else start+1
    for _ in range(max(1,end-start)):p.stdin.write(pixels[i])
p.stdin.close();assert p.wait()==0
decoded=imageio_ffmpeg.read_frames(str(video),pix_fmt='rgb24');meta=next(decoded);count=sum(1 for _ in decoded)
expected=round((phases[-1]-phases[0])/target_source_fps*fps)+1
assert count==expected and meta['fps']==fps

receipt={'state':'PROPOSED_SPEED_OPTION','source_case':'art/icon_bearer/review/varangian_cut_response_r12/CURRENT.json','source_commit':BASELINE_COMMIT,'candidate_scene_sha256':SCENE_SHA,'source_media_sha256':sha(path),'author_words':"That's good, might be a tad too fast.",'scope':'Whole swing and fabric playback together, not an independent cloth-physics adjustment. Awaiting whether the author means cloth only or the whole swing.','rate':rate,'original_source_fps':original_source_fps,'proposed_source_fps':target_source_fps,'original_active_seconds':(phases[-1]-phases[0])/original_source_fps,'proposed_active_seconds':(phases[-1]-phases[0])/target_source_fps,'source_frames':phases,'original_gif_durations_ms':old_duration,'proposed_gif_durations_ms':durations,'decoded_gif_frame_rgb_sha256':verified,'decoded_gif_frames':len(verified),'gif_pixels_identical':True,'video':{'decoded_frames':count,'fps':fps,'seconds_including_final_sample':count/fps,'pixels':'H264 encoding of the identical pre-encode RGB GIF frames; lossy decoding is not pixel-identical proof.'},'preview_tail_frames':0,'source_scene_modified':False,'physics_rebaked':False,'exported':False,'installed':False,'agent_review':'pending','author_review':'pending','limits':['90% rate is an explicit review option, not approval inferred from silence.','Native R17 pose/material/contact evidence is reused because no source or pixels change; no new native contact/velocity audit is claimed.','Original R17 cloak endpoint guard remains RED. Slower playback does not establish a settled or seamless loop.','A final cadence/export setting and game installation are separate pending work.'],'files':{p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in (gif,video)}}
(out/'media_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('90% option:',receipt['original_active_seconds'],'->',receipt['proposed_active_seconds'],'seconds;',len(verified),'pixel-identical GIF frames;',count,'video frames;',gif.stat().st_size,'GIF bytes')
