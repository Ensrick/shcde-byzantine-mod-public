"""Review packed native pixels on red/blue/yellow teams; no asset changes."""
import csv,functools,json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;data=json.loads((H/'inputs.json').read_bytes());OUT=Path(data['external_out']);review=OUT/'review';review.mkdir(exist_ok=True);root=OUT/'package/units/Hoplite/variants'
sys.path.insert(0,str(H.parent/'review/tools'));from atlas_gif import save_gif
teams={'red':np.array((220,57,46))/255,'blue':np.array((70,123,220))/255,'yellow':np.array((220,195,55))/255}
@functools.lru_cache(maxsize=8)
def page(folder,n):return Image.open(folder/f'page{n}.png').convert('RGBA'),Image.open(folder/f'page{n}_m.png').convert('RGBA')
@functools.lru_cache(maxsize=48)
def table(folder):return {int(r['slot']):r for r in csv.DictReader((folder/'frames.tsv').open(encoding='utf-8'),delimiter='\t') if int(r['alt'])==0}
def tile(key,track,slot,team='yellow',size=(180,180)):
 folder=root/key/track;r=table(folder)[slot];im,mask=page(folder,int(r['page']));x,y,w,h=(int(r[k]) for k in ('x','y','w','h'));top=im.height-y-h;color=np.array(im.crop((x,top,x+w,top+h)));m=np.array(mask.crop((x,top,x+w,top+h)));amt=m[:,:,0:1]/255;color[:,:,:3]=np.rint(color[:,:,:3]*(1-amt+amt*teams[team])).astype(np.uint8);scale=64/float(r['ppu']);sprite=Image.fromarray(color).resize((round(w*scale),round(h*scale)),Image.Resampling.NEAREST);dx=round(size[0]/2-float(r['pivot_x'])*w*scale);dy=round(size[1]-45-(1-float(r['pivot_y']))*h*scale);out=Image.new('RGBA',size,(102,95,84,255));out.alpha_composite(sprite,(dx,dy));return out.convert('RGB')
available=[p for p in data['patterns'] if (root/f'{p}_clean/body_pikeman').exists()]
if len(available)==6:
 sheet=Image.new('RGB',(6*180,3*205),(38,40,43));d=ImageDraw.Draw(sheet)
 for col,p in enumerate(available):
  for row,team in enumerate(teams):
   sheet.paste(tile(p+'_clean','body_pikeman',192,team),(col*180,row*205+20));d.text((col*180+5,row*205+3),p+' / '+team,fill='white')
 sheet.save(review/'six_shields_native.png')
key='scalloped_star_black';track='body_pikeman_dig'
if (root/key/track).exists():
 contact=Image.new('RGB',(4*180,4*205),(38,40,43));d=ImageDraw.Draw(contact)
 for row,phase in enumerate((0,16,29,45)):
  for col,f in enumerate((1,3,5,7)):
   contact.paste(tile(key,track,phase*8+f),(col*180,row*205+20));d.text((col*180+3,row*205+3),f'pose {phase+1} / facing {f}',fill='white')
 contact.save(review/'dig_native_four_angles.png')
 for name,phases in (('dig',range(60)),('fill',reversed(range(60)))):
  frames=[]
  for phase in phases:
   frame=Image.new('RGB',(4*180,205),(38,40,43));d=ImageDraw.Draw(frame)
   for col,f in enumerate((1,3,5,7)):frame.paste(tile(key,track,phase*8+f),(col*180,20));d.text((col*180+3,3),f'{name} / facing {f}',fill='white')
   frames.append(frame)
  save_gif(review/(name+'_native.gif'),frames,[20 if i%2==0 else 30 for i in range(60)])
 print('Packed native dig/fill review complete',flush=True)
