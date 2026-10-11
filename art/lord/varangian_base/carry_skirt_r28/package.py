"""Package actual renders without altering pixels; verify decoded loop order."""
from pathlib import Path
import json,hashlib,shutil
from PIL import Image,ImageDraw
root=Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28');review=root/'review_v3';out=Path('C:/Users/danjo/Downloads/Lord_Carry_Skirt_R28');out.mkdir(exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
media=json.loads((review/'render.json').read_text());records={}
for n,h in media['views'].items():
 p=review/(n+'.png');assert sha(p)==h;shutil.copyfile(p,out/p.name);assert sha(out/p.name)==h;records[p.name]=h
duration=[33,33,34]*20
for name in ['quarter','left_side']:
 files=sorted((review/(name+'_walk')).glob('*.png'));assert len(files)==60
 frames=[Image.open(p).convert('RGB') for p in files]
 # GIF's 10ms clock: alternate 30,30,40 ms for exact two-second playback.
 gif=out/(name+'_walk.gif');frames[0].save(gif,save_all=True,append_images=frames[1:],duration=[30,30,40]*20,loop=0,optimize=False,disposal=2)
 with Image.open(gif) as g:
  assert g.n_frames==60;times=[]
  for i in range(g.n_frames):g.seek(i);times.append(g.info['duration'])
  assert sum(times)==2000
 sheet=Image.new('RGB',(360*6,452*10),(42,42,42));draw=ImageDraw.Draw(sheet)
 for i,f in enumerate(frames):
  x=i%6*360;y=i//6*452;sheet.paste(f,(x,y));draw.text((x+5,y+434),f'Native frame {240+i*2}',fill='white')
 sheet.save(out/(name+'_all_frames.jpg'),quality=93)
 records[gif.name]=sha(gif);records[name+'_all_frames.jpg']=sha(out/(name+'_all_frames.jpg'))
 tiles=[frames[i] for i in [0,10,20,30,40,50]];phase=Image.new('RGB',(360*6,452),(42,42,42));d=ImageDraw.Draw(phase)
 for j,i in enumerate([0,10,20,30,40,50]):phase.paste(frames[i],(j*360,0));d.text((j*360+5,434),f'Frame {240+i*2}',fill='white')
 phase.save(out/(name+'_phases.jpg'),quality=94)
 records[name+'_phases.jpg']=sha(out/(name+'_phases.jpg'))
(out/'MEDIA.json').write_text(json.dumps(dict(candidate=media['source'],sha256=media['source_sha256'],native_fps=60,playback_frames=60,duration_ms=2000,files=records,scope='Native model renders only; GIF palette quantization, no cosmetic paint/correction. Cape hidden during arm/skirt fitting.'),indent=2))
print(out)
