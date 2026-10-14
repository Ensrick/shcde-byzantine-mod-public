"""Package completed views incrementally, with every native frame represented."""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
p=read('fit_receipt.json');assert sha(O/p['candidate'])==p['candidate_sha256'];renders=read('render_receipt.json');records=read('media_receipt.json') if (O/'media_receipt.json').exists() else {}
for name,r in renders.items():
 if name in records:continue
 assert r['candidate_sha256']==p['candidate_sha256'];folder=O/'frames'/name;files=sorted(folder.glob('*.png'));assert len(files)==163;dest=O/'video_inputs'/name;dest.mkdir(parents=True,exist_ok=False);banks=[];margins=[]
 for f in files:
  assert sha(f)==r['frames'][f.name];im=Image.open(f).convert('RGBA');assert im.size==(320,320);bbox=im.getchannel('A').point(lambda v:255 if v>8 else 0).getbbox();assert bbox is not None;margins.append(min(bbox[0],bbox[1],320-bbox[2],320-bbox[3]));bg=Image.new('RGB',im.size,(25,27,31));bg.paste(im,mask=im.getchannel('A'));bg.save(dest/f.name)
 for a in range(0,163,24):
  canvas=Image.new('RGB',(1920,1360),(25,27,31));draw=ImageDraw.Draw(canvas)
  for i,f in enumerate(files[a:a+24]):
   x=i%6*320;y=i//6*340;canvas.paste(Image.open(dest/f.name),(x,y+20));draw.text((x+3,y+3),name+' frame'+f.stem+'/162',fill='white')
  path=O/(name.replace('/','_')+f'_bank_{a//24+1:02}.jpg');canvas.save(path,quality=94);banks.append({'file':path.name,'sha256':sha(path),'frames':[a,min(a+23,162)]})
 assert min(margins)>=2,('Frame edge cutoff',name,min(margins));records[name]={'candidate_sha256':p['candidate_sha256'],'banks':banks,'minimum_alpha_margin_px':min(margins),'alpha_checked_frames':163,'video_inputs':{f.name:sha(f) for f in sorted(dest.glob('*.png'))}}
write('media_receipt.json',records);print('DEATH_BANKS_READY',list(records))
