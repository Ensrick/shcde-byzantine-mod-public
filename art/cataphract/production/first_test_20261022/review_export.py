"""Compact atlas-readback evidence, with no new renders or image-mask painting."""
from pathlib import Path
import argparse,csv,json,hashlib
import numpy as np
from PIL import Image,ImageDraw
p=argparse.ArgumentParser();p.add_argument('--art',required=True);p.add_argument('--out',required=True);p.add_argument('--only');a=p.parse_args()
root=Path(a.art).resolve();out=Path(a.out).resolve();assert out.is_relative_to(Path('C:/CodexArtReviews'))
out.mkdir(parents=True,exist_ok=True)
for folder in sorted(root.iterdir()):
 if not folder.is_dir() or (a.only and a.only!=folder.name) or not (folder/'receipt.json').exists():continue
 dest=out/(folder.name+'.png')
 if dest.exists():continue
 receipt=json.loads((folder/'receipt.json').read_text());phases=receipt['source']['phases'];rows={int(r['slot']):r for r in csv.DictReader((folder/'frames.tsv').open(),delimiter='\t')};cache={}
 def sprite(phase,facing):
  row=rows[phase*8+facing];idx=int(row['page']);x,y,w,h=[int(row[k]) for k in ['x','y','w','h']]
  if idx not in cache:
   cache[idx]=[Image.open(folder/f'page{idx}{suffix}.png').convert('RGBA') for suffix in ['','_m']]
  image,mask=cache[idx];box=(x,image.height-y-h,x+w,image.height-y);im=image.crop(box);pixels=np.asarray(im).copy();m=np.asarray(mask.crop(box))[:,:,:1]/255
  pixels[:,:,:3]=np.rint(np.clip(pixels[:,:,:3].astype(float)*(1-m+m*np.array([.78,.10,.08])),0,255)).astype('uint8')
  return Image.fromarray(pixels),round(float(row['pivot_x'])*w),round((1-float(row['pivot_y']))*h)
 samples=sorted(set([0,phases//4,phases//2,3*phases//4,phases-1]));cw,ch=340,280
 sheet=Image.new('RGB',(cw*8,ch*len(samples)+35),(53,56,58));draw=ImageDraw.Draw(sheet);draw.text((6,6),folder.name+' | final atlas readback | red team approximation | native motion unchanged',fill='white')
 for j,phase in enumerate(samples):
  for facing in range(8):
   im,px,py=sprite(phase,facing);im=im.resize((im.width,im.height),Image.Resampling.NEAREST);left=facing*cw+cw//2-px;top=35+j*ch+170-py
   sheet.paste(im,(left,top),im);draw.text((facing*cw+5,35+j*ch+5),f'phase{phase:03d} face{facing}',fill='white')
 sheet.save(dest,optimize=True)
 for page in cache.values():
  for im in page:im.close()
 print(dest,flush=True)
