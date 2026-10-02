"""Final-pose proof from actual production sprites, with red and blue team tint."""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOP=HERE.parent
out=HOP/'review/deaths_game_ready_2026-10-02';out.mkdir(parents=True,exist_ok=True)
raw=HERE/'out/scalloped_star/clean/raw'
tiles=[]
for group in ('death_back_arrow','death_forward'):
 doc=json.loads((raw/group/'frames.json').read_text())
 for facing in (2,5):
  r=next(r for r in doc['frames'] if r['phase']==24 and r['facing']==facing)
  a=np.array(Image.open(raw/group/r['image']).convert('RGBA'));m=np.array(Image.open(raw/group/r['raw_mask']).convert('RGBA'))
  bbox=Image.fromarray(a).getchannel('A').getbbox();assert bbox and a[:,:,3].any()
  for team,tint in [('red',[1,.185,.18]),('blue',[.18,.35,1])]:
   b=a.copy();amt=m[:,:,0:1]/255.;b[:,:,:3]=np.rint(b[:,:,:3]*(1-amt+amt*np.array(tint))).astype(np.uint8)
   im=Image.fromarray(b);canvas=Image.new('RGBA',im.size,(104,99,87,255));canvas.alpha_composite(im)
   l,t,rr,bb=bbox;crop=canvas.crop((l-6,t-6,rr+6,bb+6)).convert('RGB').resize(((rr-l+12)*3,(bb-t+12)*3),Image.Resampling.NEAREST)
   tiles.append((group,team,facing,crop))
W=max(im.width for _,_,_,im in tiles);H=max(im.height for _,_,_,im in tiles)+28
proof=Image.new('RGB',(W*4,H*2),(54,57,61));d=ImageDraw.Draw(proof)
for i,(group,team,facing,im) in enumerate(tiles):
 x=i%4*W;y=i//4*H;d.text((x+6,y+6),f'{group} / {team} / facing {facing}',fill='white');proof.paste(im,(x,y+28))
proof.save(out/'blood_final_poses.png')
print(out/'blood_final_poses.png')
