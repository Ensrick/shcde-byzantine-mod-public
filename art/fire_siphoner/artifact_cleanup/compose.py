"""Arrange unchanged authentic Blender renders of the two-fitting cleanup."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'r1';font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
def panel(path,label):
 im=Image.open(path).convert('RGBA');bg=Image.new('RGB',(im.width,im.height+30),(48,50,53));bg.paste(im,(0,30),im);ImageDraw.Draw(bg).text((10,4),label,fill=(235,235,235),font=font);return bg
for view in ['waist','three_quarter','side','back']:
 if not all((OUT/f'{tag}_{view}.png').exists() for tag in ['before','after']):continue
 a=panel(OUT/f'before_{view}.png','Before - detached armor fittings');b=panel(OUT/f'after_{view}.png','After - fittings removed; pose unchanged')
 sheet=Image.new('RGB',(a.width+b.width,max(a.height,b.height)),(48,50,53));sheet.paste(a,(0,0));sheet.paste(b,(a.width,0));sheet.save(OUT/f'comparison_{view}.jpg',quality=94)
clips=[]
for view in ['three_quarter','side']:
 paths=[OUT/'frames'/view/f'{i:03d}.png' for i in range(1,81,2)]
 if not all(p.exists() for p in paths):continue
 ims=[panel(p,f'Relaxed idle - {view.replace("_"," ")}') for p in paths]
 dest=OUT/f'relaxed_{view}.gif';ims[0].save(dest,save_all=True,append_images=ims[1:],duration=[120,130]*20,loop=0,disposal=2,optimize=False)
 check=Image.open(dest);assert check.n_frames==40 and sum((check.seek(i) or check.info.get('duration',0)) for i in range(check.n_frames))==5000
 tiles=[panel(p,f'Frame {1+i*2}').resize((210,245)) for i,p in enumerate(paths)];sheet=Image.new('RGB',(1680,1225),(48,50,53))
 for i,t in enumerate(tiles):sheet.paste(t,((i%8)*210,(i//8)*245))
 sheet.save(OUT/f'phases_{view}.jpg',quality=92);clips.append({'file':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'seconds':5})
(OUT/'review_manifest.json').write_text(json.dumps({'status':'Cosmetic cleanup review pending; idle motion unchanged.','clips':clips,'comparison':'Matching before/after frame 1, camera, metallic look and red team tint.','scope':'Two detached armor fittings removed; siphon and all action keys unchanged.'},indent=2),encoding='utf-8')
print('COMPOSED',len(clips),'clips')
