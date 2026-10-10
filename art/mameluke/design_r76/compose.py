from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
import numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'));O=Path(I['output']);S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));A=json.loads((H/'render_receipt.json').read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(S['scene'])==S['scene_sha256']==A['scene_sha256']
old=json.loads((H.parent/'design_r75/media_receipt.json').read_text(encoding='utf-8'));oldO=Path(json.loads((H.parent/'design_r75/intake.json').read_text(encoding='utf-8'))['output']);frames=list(range(1,33));views=A['views'];boxes={};edge=[];hashes={};sheets=[]
def native(p):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,'#f0ece4');bg.alpha_composite(im);return bg.convert('RGB')
for v in views:
 bb=[]
 for f in frames:
  p=O/'review'/v/f'p{f:03d}.png';im=Image.open(p).convert('RGBA');al=np.array(im.getchannel('A'));n=int((al[[0,-1],:]>16).sum()+(al[:,[0,-1]]>16).sum());edge.append({'view':v,'frame':f,'edge_pixels':n});bb.append(im.getchannel('A').getbbox());hashes[str(p)]=sha(p)
  before=oldO/'review'/v/f'p{f:03d}.png';assert sha(before)==old['native_png_sha256'][str(before)];bb.append(Image.open(before).getchannel('A').getbbox())
 boxes[v]=(max(0,min(b[0] for b in bb)-12),max(0,min(b[1] for b in bb)-12),min(540,max(b[2] for b in bb)+12),min(540,max(b[3] for b in bb)+12))
assert not any(r['edge_pixels'] for r in edge)
scale=min(360/max(b[2]-b[0] for b in boxes.values()),345/max(b[3]-b[1] for b in boxes.values()));clips=[];compare=[]
for f in frames:
 row=Image.new('RGB',(1080,380),'#f0ece4');d=ImageDraw.Draw(row)
 for j,v in enumerate(views):
  im=native(O/'review'/v/f'p{f:03d}.png').crop(boxes[v]);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);row.paste(im,(j*360+(360-im.width)//2,30+(345-im.height)//2));d.text((j*360+12,8),f'Absorbed stride | {v} | {(f-1)/40:.3f}s',fill='#262522')
 clips.append(row.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
 pair=Image.new('RGB',(1080,570),'#f0ece4');d=ImageDraw.Draw(pair)
 for j,(label,p) in enumerate([('Before: rigid saddle-following rider',oldO/'review'/'right'/f'p{f:03d}.png'),('After: torso and neck absorb pitch',O/'review'/'right'/f'p{f:03d}.png')]):
  pair.paste(native(p),(540*j,30));d.text((540*j+12,8),label,fill='#262522')
 compare.append(pair.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
outputs=[]
for name,seq in [('mameluke_absorbed_lance_gallop_r76.gif',clips),('mameluke_rider_before_after_r76.gif',compare)]:
 p=H/name;seq[0].save(p,save_all=True,append_images=seq[1:],duration=[20,30]*16,loop=0,optimize=True);im=Image.open(p);duration=0
 for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
 assert im.n_frames==32 and duration==800 and p.stat().st_size<5_000_000
 for i in [0,16,31]:im.seek(i);im.convert('RGB').save(H/(p.stem+f'_frame{i:02d}.png'))
 outputs.append({'file':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'duration_ms':duration,'frames':im.n_frames})
for v in views:
 for offset in [0,16]:
  sheet=Image.new('RGB',(1080,1180),'#f0ece4');d=ImageDraw.Draw(sheet)
  for j,f in enumerate(frames[offset:offset+16]):
   xx=j%4*270;yy=j//4*295;sheet.paste(native(O/'review'/v/f'p{f:03d}.png').resize((270,270),Image.Resampling.LANCZOS),(xx,yy+25));d.text((xx+8,yy+7),f'{v} f{f} {(f-1)/40:.3f}s',fill='#262522')
  p=H/f'inspect_{v}_{offset//16+1}.jpg';sheet.save(p,quality=93);sheets.append(str(p))
(H/'media_receipt.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'source_scene_sha256':I['source_scene_sha256'],'outputs':outputs,'inspection_sheets':sheets,'native_png_hashes':hashes,'framing_checks':edge,'operations':'Native frames composited at fixed cameras with fixed all-phase crop and shared scale, labels and GIF quantization only. Comparison uses exact hashed original R75 renders; no motion repaint or AI edits.','author_review':'pending','installed':False},indent=2),encoding='utf-8');print('Complete three-view loop and actual before/after ready',[(Path(r['file']).name,r['bytes']) for r in outputs])
