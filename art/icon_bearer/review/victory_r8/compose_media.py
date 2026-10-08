"""Package actual rendered frames; labels/resize only, no painted motion."""
import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageSequence

ap=argparse.ArgumentParser();ap.add_argument('--frames',required=True);ap.add_argument('--out',required=True);ap.add_argument('--baseline-frames')
a=ap.parse_args();FR=Path(a.frames);OUT=Path(a.out);OUT.mkdir(parents=True,exist_ok=True)
r=json.loads((FR/'render_receipt.json').read_text(encoding='utf-8'));views=[v[0] for v in r['views']]
font=ImageFont.truetype('arial.ttf',13)
tiles=[]
for i,f in enumerate(r['frames']):
    tile=Image.new('RGB',(576,800),(30,32,33));d=ImageDraw.Draw(tile)
    for j,v in enumerate(views):
        im=Image.open(FR/f'{v}_{i:03}.png').convert('RGB');x=j%2*288;y=j//2*400
        tile.paste(im.resize((288,384),Image.Resampling.LANCZOS),(x,y));d.text((x+6,y+385),f'{v} | {round((f-r["frames"][0])/30,2)} s',font=font,fill='white')
    tiles.append(tile)
# One shared palette sampled from every phase prevents flickering gold/cloth.
palette_source=Image.new('RGB',(576,800*len(tiles)))
for i,t in enumerate(tiles):palette_source.paste(t,(0,800*i))
palette=palette_source.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
q=[t.quantize(palette=palette,dither=Image.Dither.NONE) for t in tiles]
times=[(f-r['frames'][0])*1000/30 for f in r['frames']]
ends=times[1:]+[times[-1]+1000/30]
dur=[round(b/10)*10-round(t/10)*10 for t,b in zip(times,ends)]
gif=OUT/'victory_review.gif';q[0].save(gif,save_all=True,append_images=q[1:],duration=dur,loop=0,disposal=1,optimize=False)
with Image.open(gif) as im: decoded=[p.convert('RGB').copy() for p in ImageSequence.Iterator(im)]
assert len(decoded)==len(tiles)
artifacts=[gif]
try:
    import imageio_ffmpeg
except ImportError:
    imageio_ffmpeg=None
if imageio_ffmpeg:
    video=OUT/'victory_review.mp4'
    process=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','576x800','-r','30','-i','-',
        '-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
    for i,t in enumerate(tiles):
        count=r['frames'][i+1]-r['frames'][i] if i+1<len(tiles) else 1
        for _ in range(count):process.stdin.write(t.tobytes())
    process.stdin.close();assert process.wait()==0
    artifacts.append(video)
    stream=imageio_ffmpeg.read_frames(str(video),pix_fmt='rgb24');meta=next(stream)
    wanted={f-r['frames'][0] for f in r['frames']};decoded=[];seen=0
    for i,raw in enumerate(stream):
        seen=i+1
        if i in wanted:decoded.append(Image.frombytes('RGB',meta['size'],raw))
    assert seen==r['frames'][-1]-r['frames'][0]+1 and len(decoded)==len(tiles) and meta['fps']==30
    if a.baseline_frames:
        baseline=Path(a.baseline_frames);br=json.loads((baseline/'render_receipt.json').read_text(encoding='utf-8'))
        assert br['frames']==r['frames'] and br['views']==r['views'], 'Before/after must share cameras, sample times and duration'
        comparison=OUT/'victory_before_after.mp4'
        process=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','576x400','-r','30','-i','-',
            '-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(comparison)],stdin=subprocess.PIPE)
        for i,f in enumerate(r['frames']):
            tile=Image.new('RGB',(576,400),(30,32,33));draw=ImageDraw.Draw(tile)
            for j,p in enumerate((baseline,FR)):
                im=Image.open(p/f'quarter_{i:03}.png').convert('RGB').resize((288,384),Image.Resampling.LANCZOS)
                tile.paste(im,(j*288,0));draw.text((j*288+6,385),f'{"R7 previous" if j==0 else "R11 fixed banner/effort"} | {(f-r["frames"][0])/30:.2f}s',font=font,fill='white')
            count=r['frames'][i+1]-f if i+1<len(tiles) else 1
            for _ in range(count):process.stdin.write(tile.tobytes())
        process.stdin.close();assert process.wait()==0;artifacts.append(comparison)
for j,v in enumerate(views):
    sheet=Image.new('RGB',(8*144,math.ceil(len(decoded)/8)*208),(30,32,33));d=ImageDraw.Draw(sheet)
    for i,t in enumerate(decoded):
        x=j%2*288;y=j//2*400;crop=t.crop((x,y,x+288,y+384)).resize((144,192),Image.Resampling.LANCZOS)
        px=i%8*144;py=i//8*208;sheet.paste(crop,(px,py));d.text((px+3,py+192),f'{v} f{r["frames"][i]}',font=font,fill='white')
    p=OUT/f'sheet_{v}.jpg';sheet.save(p,quality=90);artifacts.append(p)
# Compact overview covers entry, both raises, intermediate dip and recovery.
ids=[min(range(len(r['frames'])),key=lambda i:abs(r['frames'][i]-f)) for f in (85,101,119,133,157,175)]
overview=Image.new('RGB',(6*288,800))
for i,k in enumerate(ids):
    overview.paste(decoded[k].crop((0,0,288,400)),(i*288,0))
    overview.paste(decoded[k].crop((288,0,576,400)),(i*288,400))
p=OUT/'victory_overview.jpg';overview.save(p,quality=93);artifacts.append(p)
(OUT/'media_receipt.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'frames':r['frames'],'durations_ms':dur,
    'inspection_sheets':'All69 phases decoded from actual MP4, including exact last frame; GIF decoded fallback only if ffmpeg absent.',
    'agent_review':'pending','author_review':'pending','method':'Actual Cycles frames; labels, resampling and GIF quantization only.',
    'files':{p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in artifacts}},indent=2),encoding='utf-8')
print('review ready',len(decoded),'frames',gif.stat().st_size,'GIF bytes')
