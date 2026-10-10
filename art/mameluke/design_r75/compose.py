from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
import numpy as np
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'intake.json').read_text())['output']);S=json.loads((H/'scene_receipt.json').read_text());A=json.loads((H/'render_receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(S['scene'])==S['scene_sha256']==A['scene_sha256']
views=A['views'];frames=list(range(1,33));boxes={};edge=[];hashes={}
def native(v,f):
 im=Image.open(O/'review'/v/f'p{f:03d}.png').convert('RGBA');bg=Image.new('RGBA',im.size,'#f0ece4');bg.alpha_composite(im);return bg.convert('RGB')
for v in views:
 bb=[]
 for f in frames:
  p=O/'review'/v/f'p{f:03d}.png';im=Image.open(p).convert('RGBA');al=np.array(im.getchannel('A'));n=int((al[[0,-1],:]>16).sum()+(al[:,[0,-1]]>16).sum());edge.append({'view':v,'frame':f,'edge_pixels':n});bb.append(im.getchannel('A').getbbox());hashes[str(p)]=sha(p)
 boxes[v]=(max(0,min(b[0] for b in bb)-12),max(0,min(b[1] for b in bb)-12),min(540,max(b[2] for b in bb)+12),min(540,max(b[3] for b in bb)+12))
(H/'framing_checks.json').write_text(json.dumps({'checks':edge,'failed_samples':[r for r in edge if r['edge_pixels']]},indent=2));assert not any(r['edge_pixels'] for r in edge)
scale=min(360/max(b[2]-b[0] for b in boxes.values()),345/max(b[3]-b[1] for b in boxes.values()));gif=[];sheets=[]
for f in frames:
 row=Image.new('RGB',(1080,380),'#f0ece4');d=ImageDraw.Draw(row)
 for j,v in enumerate(views):
  im=native(v,f).crop(boxes[v]);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);row.paste(im,(j*360+(360-im.width)//2,30+(345-im.height)//2));d.text((j*360+12,8),f'Forward lance | {v} | {(f-1)/40:.3f}s',fill='#262522')
 gif.append(row.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
p=H/'mameluke_forward_lance_gallop_r75.gif';gif[0].save(p,save_all=True,append_images=gif[1:],duration=[20,30]*16,loop=0,optimize=True);im=Image.open(p);duration=0
for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
assert im.n_frames==32 and duration==800 and p.stat().st_size<5_000_000
for v in views:
 for offset in [0,16]:
  sheet=Image.new('RGB',(1080,1180),'#f0ece4');d=ImageDraw.Draw(sheet)
  for j,f in enumerate(frames[offset:offset+16]):
   xx=j%4*270;yy=j//4*295;sheet.paste(native(v,f).resize((270,270),Image.Resampling.LANCZOS),(xx,yy+25));d.text((xx+8,yy+7),f'{v} f{f} {(f-1)/40:.3f}s',fill='#262522')
  path=H/f'inspect_{v}_{offset//16+1}.jpg';sheet.save(path,quality=93);sheets.append(str(path))
for i in [0,16,31]:im.seek(i);im.convert('RGB').save(H/f'inspect_encoded_{i:02d}.png')
comparison=Image.new('RGB',(1080,570),'#f0ece4');d=ImageDraw.Draw(comparison)
for j,(label,path) in enumerate([('Previous idle carry on same stride',O/'review'/'before_idle_carry_on_same_stride.png'),('Forward lance gallop carry',O/'review'/'right'/'p001.png')]):
 src=Image.open(path).convert('RGBA');bg=Image.new('RGBA',src.size,'#f0ece4');bg.alpha_composite(src);comparison.paste(bg.convert('RGB'),(540*j,30));d.text((540*j+12,8),label,fill='#262522')
comparison.save(H/'before_after.jpg',quality=94)
(H/'media_receipt.json').write_text(json.dumps({'gif':str(p),'gif_sha256':sha(p),'scene_sha256':S['scene_sha256'],'encoded_frames':im.n_frames,'duration_ms':duration,'intervals_ms':[20,30]*16,'timing_note':'GIF10ms clock: alternated20/30ms per native25ms phase,32 actual native phases and exact800ms cycle.','native_png_sha256':hashes,'inspection_sheets':sheets,'preview_operations':'Fixed all-phase crop/resize/composite/labels/GIF quantization only; no painted or AI-generated motion.','author_review':'pending','installed':False},indent=2));print('Full forward lance gallop GIF ready:',p.stat().st_size,'bytes',duration,'ms')
