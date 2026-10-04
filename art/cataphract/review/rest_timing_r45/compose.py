"""Compose native renders only; actual 20 fps timing and complete review sheets."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import timing
H=Path(__file__).resolve().parent;F=H/'frames';W=H/'_work';W.mkdir(exist_ok=True)
BG=(28,30,34)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)

def tile(path,size):
 p=Image.open(path).convert('RGBA');p.thumbnail(size,Image.Resampling.LANCZOS)
 out=Image.new('RGB',size,BG);out.paste(p,((size[0]-p.width)//2,(size[1]-p.height)//2),p);return out

def gif(pics,path):
 palette=Image.new('RGB',(pics[0].width,pics[0].height*len(pics)))
 for i,p in enumerate(pics):palette.paste(p,(0,i*p.height))
 palette=palette.quantize(colors=256)
 out=[p.quantize(palette=palette,dither=Image.Dither.NONE) for p in pics]
 out[0].save(path,save_all=True,append_images=out[1:],duration=timing.REVIEW_DURATIONS,loop=0,disposal=2,optimize=True)

assert timing.clocks(0)==timing.clocks(timing.PERIOD)
for p in range(timing.COUNT):
 # The body repeats twice while the rider completes exactly one slower loop.
 if p<36:assert abs(timing.clocks(p/20)[1]-timing.clocks((p+36)/20)[1])<1e-10

for f in [1,2]:
 gif([tile(F/f'close_f{f}_p{p:02d}.png',(512,512)) for p in timing.REVIEW_PHASES],H/f'close_f{f}.gif')
gif([tile(F/f'full_motion_p{p:02d}.png',(512,512)) for p in timing.REVIEW_PHASES],H/'full_horse_idle.gif')
paired=[]
for p in timing.REVIEW_PHASES:
 out=Image.new('RGB',(768,410),BG);d=ImageDraw.Draw(out)
 for x,f,label in [(0,1,'Front quarter'),(384,2,'Right side')]:
  out.paste(tile(F/f'close_f{f}_p{p:02d}.png',(384,384)),(x,0));d.text((x+8,386),label,font=font,fill='white')
 paired.append(out)
gif(paired,H/'close_angles.gif')
for label,pattern in [('front','close_f1_p{p:02d}.png'),('side','close_f2_p{p:02d}.png'),('mount','full_motion_p{p:02d}.png')]:
 for page in range((len(timing.REVIEW_PHASES)+23)//24):
  out=Image.new('RGB',(6*240,4*270),BG);d=ImageDraw.Draw(out)
  for i,p in enumerate(timing.REVIEW_PHASES[page*24:(page+1)*24]):
   x=(i%6)*240;y=(i//6)*270
   out.paste(tile(F/pattern.format(p=p),(240,240)),(x,y));d.text((x+8,y+242),f'{p/20:.2f}s',font=font,fill='white')
  out.save(H/f'qa_{label}_{page+1}.jpg',quality=94,subsampling=0)
out=Image.new('RGB',(4*300,2*330),BG);d=ImageDraw.Draw(out)
labels=['Front','Front right','Right','Rear right','Rear','Rear left','Left','Front left']
for f in range(8):
 x=f%4*300;y=f//4*330;out.paste(tile(F/f'full_f{f}.png',(300,300)),(x,y));d.text((x+8,y+303),labels[f],font=font,fill='white')
out.save(H/'all_angles.jpg',quality=95,subsampling=0)
media={}
for p in list(F.glob('*.png'))+list(H.glob('*.gif'))+list(H.glob('*.jpg')):
 media[str(p.relative_to(H))]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
 if p.suffix=='.gif':
  with Image.open(p) as im:
   assert im.n_frames==len(timing.REVIEW_PHASES)
   durations=[]
   for i in range(im.n_frames):im.seek(i);durations.append(im.info['duration'])
   assert durations==timing.REVIEW_DURATIONS
   media[str(p.relative_to(H))].update(frames=im.n_frames,duration_ms=sum(durations))
(H/'media_receipt.json').write_text(json.dumps(media,indent=2))
# Compact public reports; retain exact matrices and source samples locally.
for name in ['verify','probe','manifest']:
 path=H/(name+'.json')
 if not path.exists():continue
 data=json.loads(path.read_text())
 if isinstance(data.get('observations'),list):
  raw=W/(name+'_observations.json');raw.write_text(json.dumps(data['observations'],indent=2))
  data['observations']={'local_file':str(raw.relative_to(H)),'sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'phase_count':len(data['observations'])}
 data['motion']={k:v for k,v in data['motion'].items() if k not in ['samples','source_bone_order']}
 path.write_text(json.dumps(data,indent=2))
print('Composed complete 3.6-second loops; all rendered phases available in review sheets.')
