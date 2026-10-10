"""Compose unpainted native walking frames, complete action and review sheets."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
import numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);S=json.loads((H/'scene_receipt.json').read_text());A=json.loads((H/'wip_render_receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['scene_sha256']==A['scene_sha256'];frames=list(range(1,33));views=A['views'];boxes={};edge=[];hashes={};sheets=[]
def native(p):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,'#f0ece4');bg.alpha_composite(im);return bg.convert('RGB')
for v in views:
 bb=[]
 for f in frames:
  p=O/'wip_review'/v/f'p{f:03d}.png';im=Image.open(p).convert('RGBA');al=np.array(im.getchannel('A'));n=int((al[[0,-1],:]>16).sum()+(al[:,[0,-1]]>16).sum());edge.append(dict(file=str(p),edge_pixels=n));bb.append(im.getchannel('A').getbbox());hashes[str(p)]=sha(p)
 boxes[v]=(max(0,min(b[0] for b in bb)-12),max(0,min(b[1] for b in bb)-12),min(540,max(b[2] for b in bb)+12),min(540,max(b[3] for b in bb)+12))
assert not any(r['edge_pixels'] for r in edge),'Full horse or lance cropped'
outputs=[];attempts=[]
for cell in [400,360,320,300]:
 height=cell+30;scale=min(cell/max(b[2]-b[0] for b in boxes.values()),(cell-10)/max(b[3]-b[1] for b in boxes.values()));seq=[]
 for j in range(64):
  f=frames[j%32];row=Image.new('RGB',(cell*len(views),height),'#f0ece4');d=ImageDraw.Draw(row)
  for k,v in enumerate(views):
   im=native(O/'wip_review'/v/f'p{f:03d}.png').crop(boxes[v]);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);row.paste(im,(k*cell+(cell-im.width)//2,30+(cell-10-im.height)//2));d.text((k*cell+8,8),f'Slow walk WIP | {v} {j/40:.3f}s',fill='#262522')
  seq.append(row.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
 temp=O/f'encode_walk_{cell}.gif';seq[0].save(temp,save_all=True,append_images=seq[1:],duration=[20 if j%2==0 else 30 for j in range(64)],loop=0,optimize=True);attempts.append(dict(file=str(temp),cell=cell,bytes=temp.stat().st_size))
 if temp.stat().st_size<5_000_000:break
else:raise AssertionError('No planned complete animation under media cap')
p=H/'mameluke_slow_walk_lance_r81_WIP.gif';p.write_bytes(temp.read_bytes());im=Image.open(p);duration=0
for j in range(im.n_frames):im.seek(j);duration+=im.info['duration']
assert im.n_frames==64 and duration==1600
for j in [0,8,16,24,32,48,63]:im.seek(j);im.convert('RGB').save(H/f'mameluke_slow_walk_lance_r81_WIP_frame{j:02d}.png')
outputs.append(dict(file=str(p),sha256=sha(p),bytes=p.stat().st_size,duration_ms=duration,frames=im.n_frames,resolution=list(im.size)))
for v in views:
 for offset in [0,16]:
  sheet=Image.new('RGB',(1120,1240),'#f0ece4');d=ImageDraw.Draw(sheet)
  for j,f in enumerate(frames[offset:offset+16]):
   xx=j%4*280;yy=j//4*310;im=native(O/'wip_review'/v/f'p{f:03d}.png').crop(boxes[v]);im.thumbnail((275,275),Image.Resampling.LANCZOS);sheet.paste(im,(xx+(280-im.width)//2,yy+28+(275-im.height)//2));d.text((xx+8,yy+8),f'{v} f{f} {(f-1)/40:.3f}s',fill='#262522')
  p=H/f'inspect_{v}_{offset//16+1}.jpg';sheet.save(p,quality=94);sheets.append(str(p))
(H/'wip_media_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],outputs=outputs,inspection_sheets=sheets,native_png_sha256=hashes,framing_checks=edge,display_budget_attempts=attempts,operations='96 actual Cycles PNGs, fixed crop and shared scale. Full original 32 phase walk repeated twice; alternating 20/30ms GIF display approximates native40fps with exact1.6sec total. No AI painting, no pose changes in composition.',review_state='WIP only; rear barding intersects hind legs. Equipment gate remains FAILED. No promotion/export/install.',author_review='pending',installed=False),indent=2));print('## complete native slow walk media',outputs,flush=True)
