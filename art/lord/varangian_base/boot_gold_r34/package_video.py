"""Verified full-frame video and review sheets; no cosmetic raster editing."""
from pathlib import Path
import hashlib,json,shutil,subprocess
import numpy as np
from PIL import Image,ImageDraw
OWN=Path(__file__).resolve().parent
ROOT=Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34')
OUT=Path('C:/Users/danjo/Downloads/Lord_Boot_Gold_R34')
FF=Path('C:/Users/danjo/AppData/Local/Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe')
PROBE=Path('C:/Users/danjo/AppData/Local/Programs/youtube-dl-gui/resources/app.asar.unpacked/binaries/ffprobe.exe')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
transport=json.loads((OWN/'VIDEO_TRANSPORT_AUDIT.json').read_text())
assert sha(FF)==transport['ffmpeg']['sha256'] and sha(PROBE)==transport['ffprobe']['sha256']
OUT.mkdir(exist_ok=False);records={};video_records={};native=None
for view in ['quarter','right_quarter','left_side']:
    folder=ROOT/('review__'+view);r=json.loads((folder/'render.json').read_text());assert r['view']==view and sha(r['source'])==r['source_sha256']
    if native is None:native=r['source_sha256']
    assert native==r['source_sha256'];frames=[]
    paths=sorted((folder/(view+'_walk')).glob('*.png'));assert len(paths)==60
    for p in paths:
        assert sha(p)==r['frames'][p.name];im=Image.open(p).convert('RGB');assert im.size==(360,432);frames.append(im)
    still=folder/(view+'.png');assert sha(still)==r['still_sha256'];shutil.copyfile(still,OUT/still.name);records[still.name]=sha(OUT/still.name)
    video=OUT/(view+'_walk.mp4')
    command=[str(FF),'-hide_banner','-loglevel','error','-nostdin','-n','-framerate','30','-start_number','0','-i',str(paths[0].parent/'%03d.png'),'-frames:v','60','-an','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(video)]
    subprocess.run(command,check=True,capture_output=True,timeout=120)
    info=json.loads(subprocess.check_output([str(PROBE),'-v','error','-select_streams','v:0','-show_streams','-of','json',str(video)],timeout=60))['streams'][0]
    assert int(info['nb_frames'])==60 and info['width']==360 and info['height']==432 and info['r_frame_rate']=='30/1' and abs(float(info['duration'])-2)<.001
    raw=subprocess.check_output([str(FF),'-hide_banner','-loglevel','error','-nostdin','-i',str(video),'-f','rawvideo','-pix_fmt','rgb24','pipe:1'],timeout=60)
    assert len(raw)==60*360*432*3
    decoded=np.frombuffer(raw,np.uint8).reshape(60,432,360,3);errors=[]
    for j,im in enumerate(frames):errors.append(float(np.abs(decoded[j].astype(np.int16)-np.array(im,dtype=np.int16)).mean()))
    assert max(errors)<5 and np.mean(errors)<3,('Video transport deviation',errors)
    for page in range(3):
        # All decoded frames shown once, at native video resolution.
        sheet=Image.new('RGB',(1800,1808),(42,42,42));draw=ImageDraw.Draw(sheet)
        for j in range(20):
            i=page*20+j;x=j%5*360;y=j//5*452;sheet.paste(Image.fromarray(decoded[i]),(x,y));draw.text((x+5,y+434),f'Native {240+i*2}; video {i}',fill='white')
        p=OUT/f'{view}_frames_{page+1}.jpg';sheet.save(p,quality=92);records[p.name]=sha(p)
    records[video.name]=sha(video)
    video_records[view]={'bytes':video.stat().st_size,'frames':60,'duration_seconds':2,'fps':30,'encoded_command':command,'mean_abs_rgb_error':float(np.mean(errors)),'max_frame_mean_abs_rgb_error':max(errors),'native_png_bytes':sum(p.stat().st_size for p in paths),'source_png_hashes':r['frames'],'all_frames_decoded':True,'all_frames_contact_sheeted':True}
    print('Verified MP4',view,video.stat().st_size,flush=True)
original=Path('C:/Users/danjo/Downloads/Lord_Purple_R33/quarter.png')
comparison=Image.new('RGB',(1280,750),(42,42,42));draw=ImageDraw.Draw(comparison)
comparison.paste(Image.open(original).convert('RGB'),(0,30));comparison.paste(Image.open(OUT/'quarter.png').convert('RGB'),(640,30));draw.text((12,9),'R33 before: steel boot splints',fill='white');draw.text((652,9),'R34 gold boot splints; preserved purple cloth',fill='white')
p=OUT/'comparison.jpg';comparison.save(p,quality=94);records[p.name]=sha(p)
details=ROOT/'details';proof=json.loads((details/'render.json').read_text());assert proof['candidate_sha256']==native
for name,h in proof['images'].items():
    assert sha(details/name)==h;shutil.copyfile(details/name,OUT/name);records[name]=sha(OUT/name)
boots=Image.new('RGB',(1280,670),(42,42,42));draw=ImageDraw.Draw(boots);boots.paste(Image.open(OUT/'boots_before.png').convert('RGB'),(0,30));boots.paste(Image.open(OUT/'boots_after.png').convert('RGB'),(640,30));draw.text((12,9),'R33 original steel splints',fill='white');draw.text((652,9),'R34 matching gold; original leather and cloth',fill='white');p=OUT/'boots_comparison.jpg';boots.save(p,quality=94);records[p.name]=sha(p)
(OUT/'MEDIA.json').write_text(json.dumps({'native_sha256':native,'files':records,'videos':video_records,'ffmpeg_sha256':sha(FF),'ffprobe_sha256':sha(PROBE),'scope':'Private boot metal shader only. Lossy video RGB transport bounded and all180 frames decoded/sheeted; actual geometry separately exact. No GIF or raster recoloring. Intermediate cleanup only after visual review.'},indent=2),encoding='utf-8')
print('R34 review package',OUT,flush=True)
