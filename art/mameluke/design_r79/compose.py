"""Full native action sheets and phone-size GIFs, fixed framing across phases."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
import numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);S=json.loads((H/'scene_receipt.json').read_text());A=json.loads((H/'render_receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['scene_sha256']==A['scene_sha256'];frames=list(range(1,181,2));views=A['views'];boxes={};edge=[];hashes={};sheets=[]
def native(p):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,'#f0ece4');bg.alpha_composite(im);return bg.convert('RGB')
for v in views:
 bb=[]
 for f in frames:
  paths=[O/'review'/v/f'p{f:03d}.png']+([O/'before/right'/f'p{f:03d}.png'] if v=='right' else [])
  for p in paths:
   im=Image.open(p).convert('RGBA');al=np.array(im.getchannel('A'));n=int((al[[0,-1],:]>16).sum()+(al[:,[0,-1]]>16).sum());edge.append({'file':str(p),'edge_pixels':n});bb.append(im.getchannel('A').getbbox());hashes[str(p)]=sha(p)
 boxes[v]=(max(0,min(b[0] for b in bb)-12),max(0,min(b[1] for b in bb)-12),min(540,max(b[2] for b in bb)+12),min(540,max(b[3] for b in bb)+12))
assert not any(r['edge_pixels'] for r in edge),'Full horse or saber cropped'
outputs=[];encoding=[]
for name,kind in [('mameluke_cheer_saber_r79.gif','primary'),('mameluke_alert_vs_cheer_r79.gif','comparison')]:
 # Fixed planned display budget: retain every native phase and 50ms timing.
 # Pick the largest display that meets the phone-size cap; native PNGs unchanged.
 for cell in [320,300,280,260]:
  height=cell+20;scale=min(cell/max(b[2]-b[0] for b in boxes.values()),(cell-15)/max(b[3]-b[1] for b in boxes.values()));seq=[]
  for f in frames:
   configs=[('Cheer | '+v,O/'review'/v/f'p{f:03d}.png',boxes[v]) for v in views] if kind=='primary' else [('Approved idle (matched clock)',O/'before/right'/f'p{f:03d}.png',boxes['right']),('Mounted saber cheer',O/'review/right'/f'p{f:03d}.png',boxes['right'])]
   row=Image.new('RGB',(cell*len(configs),height),'#f0ece4');d=ImageDraw.Draw(row)
   for j,(label,p,box) in enumerate(configs):
    im=native(p).crop(box);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);row.paste(im,(j*cell+(cell-im.width)//2,30+(cell-15-im.height)//2));d.text((j*cell+8,8),label+f' {(f-1)/40:.2f}s',fill='#262522')
   seq.append(row.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
  temp=O/f'encode_{kind}_{cell}.gif';seq[0].save(temp,save_all=True,append_images=seq[1:],duration=50,loop=0,optimize=True);encoding.append({'file':str(temp),'cell':cell,'bytes':temp.stat().st_size})
  if temp.stat().st_size<5_000_000:break
 else:raise AssertionError('No planned display encode meets cap')
 p=H/name;p.write_bytes(temp.read_bytes());im=Image.open(p);duration=0
 for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
 assert im.n_frames==90 and duration==4500 and p.stat().st_size<5_000_000
 for i in [0,45,89]:im.seek(i);im.convert('RGB').save(H/(p.stem+f'_frame{i:02d}.png'))
 outputs.append({'file':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'duration_ms':duration,'frames':im.n_frames,'resolution':list(im.size)})
for v in views:
 for offset in range(0,90,24):
  chunk=frames[offset:offset+24];sheet=Image.new('RGB',(1080,295*((len(chunk)+3)//4)),'#f0ece4');d=ImageDraw.Draw(sheet)
  for j,f in enumerate(chunk):
   xx=j%4*270;yy=j//4*295;im=native(O/'review'/v/f'p{f:03d}.png').crop(boxes[v]);im.thumbnail((265,260),Image.Resampling.LANCZOS);sheet.paste(im,(xx+(270-im.width)//2,yy+25+(260-im.height)//2));d.text((xx+8,yy+7),f'{v} f{f} {(f-1)/40:.2f}s',fill='#262522')
  p=H/f'inspect_{v}_{offset//24+1}.jpg';sheet.save(p,quality=93);sheets.append(str(p))
(H/'media_receipt.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'outputs':outputs,'inspection_sheets':sheets,'native_png_sha256':hashes,'framing_checks':edge,'display_budget_attempts':encoding,'operations':'Actual production Cycles frames; fixed crop/shared scale, labels, GIF quantization. Source comparison freshly rendered with identical camera/lighting at mapped original phases. No AI painting.','author_review':'pending','installed':False},indent=2),encoding='utf-8');print('Complete native cheer media ready',[(Path(r['file']).name,r['bytes']) for r in outputs])
