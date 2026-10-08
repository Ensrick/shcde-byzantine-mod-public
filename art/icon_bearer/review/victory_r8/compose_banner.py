"""Package every actual close banner phase and a decoded inspection sheet."""
import argparse,hashlib,json,math,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import imageio_ffmpeg
ap=argparse.ArgumentParser();ap.add_argument('--frames',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
fr=Path(a.frames);out=Path(a.out);out.mkdir(exist_ok=True,parents=True)
r=json.loads((fr/'render_receipt.json').read_text(encoding='utf-8'));assert len(r['views'])==1
font=ImageFont.truetype('arial.ttf',14);tiles=[]
for i,f in enumerate(r['frames']):
    im=Image.open(fr/f'banner_{i:03}.png').convert('RGB').resize((324,432),Image.Resampling.LANCZOS)
    tile=Image.new('RGB',(324,456),(30,32,33));tile.paste(im,(0,0));ImageDraw.Draw(tile).text((6,438),f'Banner physics | {(f-r["frames"][0])/30:.2f}s',fill='white',font=font);tiles.append(tile)
p=out/'banner_close.mp4'
proc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','324x456','-r','30','-i','-',
 '-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(p)],stdin=subprocess.PIPE)
for i,t in enumerate(tiles):
    count=r['frames'][i+1]-r['frames'][i] if i+1<len(tiles) else 1
    for _ in range(count):proc.stdin.write(t.tobytes())
proc.stdin.close();assert proc.wait()==0
g=imageio_ffmpeg.read_frames(str(p),pix_fmt='rgb24');meta=next(g);decoded=[]
wanted={f-r['frames'][0] for f in r['frames']};seen=0
for i,b in enumerate(g):
    seen=i+1
    if i in wanted:decoded.append(Image.frombytes('RGB',meta['size'],b))
assert seen==136 and len(decoded)==len(tiles) and meta['fps']==30
sheet=Image.new('RGB',(8*162,math.ceil(len(decoded)/8)*240),(30,32,33));d=ImageDraw.Draw(sheet)
for i,t in enumerate(decoded):
    x=i%8*162;y=i//8*240;sheet.paste(t.resize((162,228),Image.Resampling.LANCZOS),(x,y));d.text((x+2,y+228),f'f{r["frames"][i]}',fill='white',font=font)
s=out/'banner_decoded_sheet.jpg';sheet.save(s,quality=92)
(out/'banner_media_receipt.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'frames':r['frames'],'decoded_video_frames':136,
 'agent_review':'pending','author_review':'pending','files':{f.name:{'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'bytes':f.stat().st_size} for f in (p,s)}},indent=2),encoding='utf-8')
print('Close banner packaged',len(tiles),'phases',p.stat().st_size,'bytes')
