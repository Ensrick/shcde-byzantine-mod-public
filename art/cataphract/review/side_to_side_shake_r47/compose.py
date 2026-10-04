"""Complete side-to-side shake at actual time and both inspection angles."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import timing
H=Path(__file__).resolve().parent;W=H/'_work';BG=(28,30,34)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def tile(path,size):
    im=Image.open(path).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
    out=Image.new('RGB',size,BG);out.paste(im,((size[0]-im.width)//2,(size[1]-im.height)//2),im);return out
def gif(pics,path,durations):
    palette=Image.new('RGB',(pics[0].width,pics[0].height*len(pics)))
    for i,p in enumerate(pics):palette.paste(p,(0,i*p.height))
    palette=palette.quantize(colors=256)
    frames=[p.quantize(palette=palette,dither=Image.Dither.NONE) for p in pics]
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=True)

for kind in ['head_shake']:
    phases=timing.review_phases(kind);durations=timing.durations(kind)
    for view,size in [('full',512),('head',384)]:
        gif([tile(H/'frames'/kind/f'{view}_p{p:02d}.png',(size,size)) for p in phases],H/f'{kind}_{view}.gif',durations)
        for page in range((len(phases)+23)//24):
            out=Image.new('RGB',(6*240,4*270),BG);d=ImageDraw.Draw(out)
            for i,p in enumerate(phases[page*24:(page+1)*24]):
                x=i%6*240;y=i//6*270
                out.paste(tile(H/'frames'/kind/f'{view}_p{p:02d}.png',(240,240)),(x,y))
                d.text((x+8,y+242),f'{p/20:.2f}s',font=font,fill='white')
            out.save(H/f'qa_{kind}_{view}_{page+1}.jpg',quality=94,subsampling=0)
media={}
for path in list((H/'frames').rglob('*.png'))+list(H.glob('*.gif'))+list(H.glob('*.jpg')):
    media[str(path.relative_to(H))]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size}
    if path.suffix=='.gif':
        with Image.open(path) as im:
            durations=[]
            for i in range(im.n_frames):im.seek(i);durations.append(im.info['duration'])
            assert sum(durations)==3600
            media[str(path.relative_to(H))].update(frames=im.n_frames,duration_ms=sum(durations))
(H/'media_receipt.json').write_text(json.dumps(media,indent=2))
path=H/'manifest.json';data=json.loads(path.read_text())
# Correct the obsolete R45 camera-label metadata from the first R46 run.
data.pop('close_camera_centers',None)
data['review_cameras']={'full':{'center':[0,-.02,1.28],'direction':[.72,.7,-.24],'ortho_scale':3.35,'resolution':[512,512]},'head':{'center':[0,-1.08,1.58],'direction':[-.6,.8,-.13],'ortho_scale':1.25,'resolution':[384,384]}}
turn=H.parent/'separate_head_idles_r46'
data['unchanged_gentle_turn']={'review':'art/cataphract/review/separate_head_idles_r46/README.md','manifest_sha256':hashlib.sha256((turn/'manifest.json').read_bytes()).hexdigest()}
assert (H/'idle_selector.py').read_bytes()==(turn/'idle_selector.py').read_bytes()
if isinstance(data['observations'],list):
    raw=W/'observations.json';raw.write_text(json.dumps(data['observations'],indent=2))
    data['observations']={'local_file':str(raw.relative_to(H)),'sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'count':len(data['observations'])}
data['motion']={k:v for k,v in data['motion'].items() if k not in ['samples','source_bone_order']}
path.write_text(json.dumps(data,indent=2))
print('Side-to-side shake composed at actual timing; R46 gentle turn unchanged.')
