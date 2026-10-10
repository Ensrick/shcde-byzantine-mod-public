"""Native frame media packaging, no invented/interpolated frames."""
import json,sys
from PIL import Image,ImageDraw
from common import *
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
views=sys.argv[1:] or ['game','quarter','side']
assert views and all(view in ('game','quarter','side') for view in views)
rec=json.loads((OUT/'media_receipt.json').read_text()) if (OUT/'media_receipt.json').exists() else {}
assert all(value['candidate_sha256']==r['candidate_sha256'] for value in rec.values())
for view in views:
 assert view not in rec,'Already packaged: never mix or overwrite frame banks'
 folder=OUT/'frames'/view;files=sorted(folder.glob('*.png'));assert [int(p.stem) for p in files]==list(range(163))
 dest=OUT/'video_frames'/view;dest.mkdir(parents=True,exist_ok=True);assert not list(dest.glob('*.png'))
 images=[]
 for p in files:
  im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(42,45,48,255));bg.alpha_composite(im);bg=bg.convert('RGB');ImageDraw.Draw(bg).text((8,8),f'{view}  {p.stem}',fill='white');bg.save(dest/p.name);images.append(bg)
 banks=[]
 for part,start in enumerate(range(0,163,25),1):
  ims=images[start:start+25];bank=Image.new('RGB',(2000,400*((len(ims)+4)//5)),(42,45,48))
  for i,im in enumerate(ims):bank.paste(im,((i%5)*400,(i//5)*400))
  p=OUT/f'{view}_bank_{part:02}.jpg';bank.save(p,quality=94);banks.append({'path':p.name,'sha256':sha(p),'frames':[start,start+len(ims)-1]})
 rec[view]={'candidate_sha256':r['candidate_sha256'],'frames':{p.name:sha(p) for p in files},'banks':banks}
record('media_receipt.json',rec)
print('PACKAGED',len(rec)*163,'native frames; views:',list(rec),flush=True)
