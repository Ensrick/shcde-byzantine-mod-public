"""Inspect exported paired pixels and the seat shift at native pixel size.
Red preview tint is illustrative; actual in-game shader/palette remains author QA.
"""
from pathlib import Path
import json,math,numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;work=R/'art/border_rider/game_ready_r138/_work/finished'
anchor=json.loads((O/'evidence/seat-anchors.json').read_bytes())['anchors']
def layer(action,sample,facing,which):
 p=work/action/f'{sample:03d}_{facing}_{which}.png';mask=p.with_name(p.stem+'_m.png')
 im=Image.open(p).convert('RGBA');a=np.asarray(im).copy();r=np.asarray(Image.open(mask))[:,:,0:1]/255.
 a[:,:,:3]=np.round(a[:,:,:3]*((1-r)+r*np.array([.88,.17,.13]))).clip(0,255).astype('uint8');return Image.fromarray(a)
def frame(action,sample,facing,lower=None):
 lower=sample if lower is None else lower;lo=layer(action,lower,facing,'lower');up=layer(action,sample,facing,'upper')
 if lower!=sample:
  delta=np.array(anchor[action][lower])-anchor[action][sample];theta=math.radians((3-facing)*45);x,y,z=delta;c,s=math.cos(theta),math.sin(theta)
  dx=round((c*x-s*y)*57.37);dy=-round((.5*(s*x+c*y)+math.sqrt(.75)*z)*57.37);shift=Image.new('RGBA',up.size);shift.alpha_composite(up,(dx,dy));up=shift
 return Image.alpha_composite(lo,up)
def sheet(name,rows):
 canvas=Image.new('RGB',(8*185,len(rows)*250),(51,53,56));draw=ImageDraw.Draw(canvas)
 for row,(action,phase) in enumerate(rows):
  for facing in range(8):
   im=frame(action,phase,facing);bounds=im.getbbox();im=im.crop(bounds);x=facing*185+(185-im.width)//2;y=row*250+235-im.height;canvas.paste(im,(x,y),im);draw.text((facing*185+8,row*250+6),f'{action} f{facing}',fill='white')
 canvas.save(O/'evidence'/name)
sheet('native-pixel-proof.png',[('spear_relaxed',0),('spear_attentive',22),('riding',8),('medium',18),('death',63),('arrow_death',63)])
if (work/'moving_aim_0/frames.json').exists():
 pairs=[]
 for lower in [0,13,26,7,20,1,14,27]:pairs.append(('moving_aim_0',16,lower))
 canvas=Image.new('RGB',(8*220,8*245),(51,53,56));d=ImageDraw.Draw(canvas)
 for row,(_,up,low) in enumerate(pairs):
  for f in range(8):
   im=frame('moving_aim_0',up,f,low);im=im.crop(im.getbbox());canvas.paste(im,(f*220+(220-im.width)//2,row*245+225-im.height),im);d.text((f*220+6,row*245+5),f'f{f} shot{up}/gait{low}',fill='white')
 canvas.save(O/'evidence/independent-seat-proof.png')
print('Native-pixel sheets generated; palette tint illustrative, actual sprite pixels/masks retained.')
