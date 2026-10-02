"""Arrange authentic PNGs; no retouching, generation, or sprite masking."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'r1';font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
def panel(path,label):
 im=Image.open(path).convert('RGBA');bg=Image.new('RGB',(im.width,im.height+30),(48,50,53));bg.paste(im,(0,30),im);ImageDraw.Draw(bg).text((10,4),label,fill=(235,235,235),font=font);return bg
complete=[]
for view in ['three_quarter','side','sprite']:
 paths=[OUT/'frames'/view/f'{i:03d}.png' for i in range(1,81,2)]
 if not all(p.exists() for p in paths):continue
 ims=[panel(p,f'Victory cheer - {view.replace("_"," ")}') for p in paths]
 dest=OUT/f'cheer_{view}.gif';ims[0].save(dest,save_all=True,append_images=ims[1:],duration=[70]*40,loop=0,disposal=2,optimize=False)
 test=Image.open(dest);total=sum((test.seek(i) or test.info.get('duration',0)) for i in range(test.n_frames));assert test.n_frames==40 and total==2800
 tiles=[panel(p,f'Frame {1+i*2}').resize((210,245)) for i,p in enumerate(paths)]
 sheet=Image.new('RGB',(210*8,245*5),(48,50,53))
 for i,t in enumerate(tiles):sheet.paste(t,((i%8)*210,(i//8)*245))
 sheet.save(OUT/f'phases_{view}.jpg',quality=92);complete.append(dest.name)
paths=[(frame,view,OUT/'proof'/view/f'{frame:03d}.png') for frame in [1,29,41,61] for view in ['front','side','back','three_quarter']]
if all(p.exists() for f,v,p in paths):
 sheet=Image.new('RGB',(1680,1960),(48,50,53))
 for i,(frame,view,p) in enumerate(paths):sheet.paste(panel(p,f'Frame {frame} - {view.replace("_"," ")}'),((i%4)*420,(i//4)*490))
 sheet.save(OUT/'proof_comparison.jpg',quality=94)
if len(complete)==3:
 manifest={'status':'Author preview review pending; no export or installation.','clips':complete,'preview_seconds':2.8,'rendering':'Actual model, Cycles sprite lighting, R22 red team tint, eight samples/denoising. Compositor only arranges renders.','files':[{'name':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(OUT.glob('*.gif'))]}
 (OUT/'review_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('COMPOSED',complete)
