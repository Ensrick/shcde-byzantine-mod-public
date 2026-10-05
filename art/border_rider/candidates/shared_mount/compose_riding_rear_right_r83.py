"""R83 native full-horse playback, phase banks and integrity receipts."""
import sys,json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/riding_rear_right_r83'
sys.path.insert(0,str(OUT.parent/'rear_smooth_r78/_tools'))
import imageio_ffmpeg

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    receipt=OUT/'review_receipt.json';r=json.loads(receipt.read_text());assert r['checks_pass']
    for path,h in r['frames'].items():assert sha(OUT/path)==h
    count=r['native_output_count'];fps=r['native_fps'];durations=[round((i+1)*1000/fps/10)*10-round(i*1000/fps/10)*10 for i in range(count)]
    paths=[]
    for v in ('side','game'):
        images=[media.panel(OUT/'_frames'/v/f'{i+1:03d}.png',f'Rear-rear-right riding shot / {v}',448) for i in range(count)]
        swatches=Image.new('RGB',(512,((count+7)//8)*64),media.BG)
        for i,im in enumerate(images):swatches.paste(im.resize((64,64)),((i%8)*64,(i//8)*64))
        palette=swatches.quantize(colors=128,method=Image.Quantize.MEDIANCUT)
        frames=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in images]
        path=OUT/f'{v}.gif';frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=True,disposal=2);paths.append(path)
        with Image.open(path) as gif:
            total=0
            for i in range(gif.n_frames):gif.seek(i);total+=gif.info['duration']
            assert total==4000
        sheet=Image.new('RGB',(1152,32+10*132),media.BG)
        ImageDraw.Draw(sheet).text((8,4),f'R83 / rear-right riding shot / {v} / complete native30fps cycle',font=media.FONT,fill=(238,233,221))
        for i in range(count):sheet.paste(media.panel(OUT/'_frames'/v/f'{i+1:03d}.png',f'{i/fps:.2f}s',96),((i%12)*96,32+(i//12)*132))
        path=OUT/f'{v}_phases.jpg';sheet.save(path,quality=96);paths.append(path)
    exe=Path(imageio_ffmpeg.get_ffmpeg_exe());video=OUT/'rear_right_riding_two_views.mp4'
    cmd=[str(exe),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1344x708','-framerate',str(fps),'-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','19','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(video)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,creationflags=0x08000000)
    for repeat in range(3):
        for i in range(count):
            im=Image.new('RGB',(1344,708),media.BG)
            for j,v in enumerate(('side','game')):im.paste(media.panel(OUT/'_frames'/v/f'{i+1:03d}.png',f'Rear-rear-right riding shot / {v}',672),(j*672,0))
            proc.stdin.write(im.tobytes())
    proc.stdin.close();proc.stdin=None;_,err=proc.communicate();assert proc.returncode==0,err.decode(errors='replace')
    decode=subprocess.run([str(exe),'-hide_banner','-i',str(video),'-f','null','-'],capture_output=True,text=True,creationflags=0x08000000)
    assert decode.returncode==0 and '30 fps' in decode.stderr and '1344x708' in decode.stderr
    assert 'frame=360' in decode.stderr.replace(' ','')
    (OUT/'video_decode_log.txt').write_text('\n'.join(line.rstrip() for line in decode.stderr.splitlines())+'\n',encoding='utf-8');paths.append(video)
    comparison=Image.new('RGB',(1536,616),media.BG)
    ImageDraw.Draw(comparison).text((8,4),'Matched native phases: accepted right R82 (top), rear-right R83 (bottom)',font=media.FONT,fill=(238,233,221))
    for row,root in enumerate((OUT.parent/'riding_right_r82',OUT)):
        for col,i in enumerate((0,25,55,62,70,90)):
            comparison.paste(media.panel(root/'_frames/game'/f'{i+1:03d}.png',f'{i/fps:.2f}s',256),(col*256,32+row*292))
    path=OUT/'matched_right_rear_right.jpg';comparison.save(path,quality=96);paths.append(path)
    (OUT/'media_receipt.json').write_text(json.dumps(dict(source_receipt_sha256=sha(receipt),composer_sha256=sha(Path(__file__)),native_fps=fps,native_output_count=count,bitmap_interpolation=False,
        media_sha256={p.name:sha(p) for p in paths},gif_duration_ms=4000,video_frames=360,video_seconds=12,video_decode_verified=True,encoder_path=str(exe),encoder_sha256=sha(exe)),indent=2))
if __name__=='__main__':main()
