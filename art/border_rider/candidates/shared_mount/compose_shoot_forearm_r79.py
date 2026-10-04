"""R79: native30fps MP4 and correctly timed GIFs from the exact rendered frames."""
import sys,json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/shoot_forearm_r79'
sys.path.insert(0,str(OUT.parent/'rear_smooth_r78/_tools'))
import imageio_ffmpeg

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save_gif(images,path,durations):
    swatches=Image.new('RGB',(512,((len(images)+7)//8)*64),media.BG)
    for i,im in enumerate(images):swatches.paste(im.resize((64,64)),((i%8)*64,(i//8)*64))
    palette=swatches.quantize(colors=128,method=Image.Quantize.MEDIANCUT)
    frames=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in images]
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=True,disposal=2)
    with Image.open(path) as gif:
        total=0
        for i in range(gif.n_frames):gif.seek(i);total+=gif.info['duration']
        assert total==sum(durations)
    assert path.stat().st_size<5*1024*1024

def main():
    receipt=OUT/'review_receipt.json';r=json.loads(receipt.read_text());assert r['checks_pass']
    for p,h in r['frames'].items():assert sha(OUT/p)==h
    count=len(r['checks']);durations=r['gif_durations_ms'];assert sum(durations)==3600
    for view,name in [('front_left','rear_front.gif'),('rear_left','rear_back.gif')]:
        images=[media.panel(OUT/'_frames'/view/'rear'/f'{phase:03d}.png','Rear shot / '+view.replace('_',' '),384) for phase in range(1,count+1)]
        save_gif(images,OUT/name,durations)
        sheet=Image.new('RGB',(1152,32+((count+11)//12)*132),media.BG)
        ImageDraw.Draw(sheet).text((8,4),'R79 / '+view+' / 30fps native continuous motion',font=media.FONT,fill=(238,233,221))
        for phase in range(1,count+1):sheet.paste(media.panel(OUT/'_frames'/view/'rear'/f'{phase:03d}.png',f'{(phase-1)/30:.2f}s',96),(((phase-1)%12)*96,32+((phase-1)//12)*132))
        sheet.save(OUT/f'{view}_phases.jpg',quality=96)
    exe=Path(imageio_ffmpeg.get_ffmpeg_exe());video=OUT/'forearm_two_views.mp4'
    command=[str(exe),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1024x548','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','19','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(video)]
    proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,creationflags=0x08000000)
    for repeat in range(3):
        for phase in range(1,count+1):
            im=Image.new('RGB',(1024,548),media.BG)
            for k,v in enumerate(('front_left','rear_left')):im.paste(media.panel(OUT/'_frames'/v/'rear'/f'{phase:03d}.png',v.replace('_',' ')),(k*512,0))
            proc.stdin.write(im.tobytes())
    proc.stdin.close();proc.stdin=None;_,err=proc.communicate();assert proc.returncode==0,err.decode(errors='replace')
    probe=subprocess.run([str(exe),'-hide_banner','-i',str(video),'-f','null','-'],capture_output=True,text=True,creationflags=0x08000000)
    assert probe.returncode==0 and '30 fps' in probe.stderr and '1024x548' in probe.stderr
    assert 'frame=  324' in probe.stderr or 'frame=324' in probe.stderr.replace(' ','')
    (OUT/'video_decode_log.txt').write_text(probe.stderr,encoding='utf-8')
    (OUT/'media_receipt.json').write_text(json.dumps(dict(source_receipt_sha256=sha(receipt),generated_bitmap_intermediates=False,native_fps=30,native_poses=count,
        gifs={p.name:dict(sha256=sha(p),bytes=p.stat().st_size,duration_ms=3600) for p in OUT.glob('*.gif')},
        video=dict(path=video.name,sha256=sha(video),bytes=video.stat().st_size,fps=30,frame_count=324,loop_repetitions=3,duration_s=10.8,encoder_path=str(exe),encoder_sha256=sha(exe),encoder_package='imageio-ffmpeg==0.6.0',decode_verified=True)),indent=2),encoding='utf-8')
if __name__=='__main__':main()
