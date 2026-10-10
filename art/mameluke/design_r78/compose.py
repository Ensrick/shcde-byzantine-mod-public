from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
import numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'));O=Path(I['output']);S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));A=json.loads((H/'render_receipt.json').read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['scene_sha256']==A['scene_sha256'];frames=list(range(1,145,2));views=A['views'];boxes={};edge=[];hashes={};sheets=[]
oldO=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r74/saber');oldreceipt=json.loads((H.parent/'design_r74/saber_media_receipt.json').read_text(encoding='utf-8'))
def native(p):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,'#f0ece4');bg.alpha_composite(im);return bg.convert('RGB')
for v in views:
 bb=[]
 for f in frames:
  p=O/'review'/v/f'p{f:03d}.png';im=Image.open(p).convert('RGBA');al=np.array(im.getchannel('A'));n=int((al[[0,-1],:]>16).sum()+(al[:,[0,-1]]>16).sum());edge.append({'view':v,'frame':f,'edge_pixels':n});bb.append(im.getchannel('A').getbbox());hashes[str(p)]=sha(p)
 boxes[v]=(max(0,min(b[0] for b in bb)-12),max(0,min(b[1] for b in bb)-12),min(540,max(b[2] for b in bb)+12),min(540,max(b[3] for b in bb)+12))
assert not any(r['edge_pixels'] for r in edge),'Full horse/saber clipped'
scale=min(320/max(b[2]-b[0] for b in boxes.values()),305/max(b[3]-b[1] for b in boxes.values()));clip=[];compare=[]
for f in frames:
 row=Image.new('RGB',(960,340),'#f0ece4');d=ImageDraw.Draw(row)
 for j,v in enumerate(views):
  im=native(O/'review'/v/f'p{f:03d}.png').crop(boxes[v]);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);row.paste(im,(j*320+(320-im.width)//2,30+(305-im.height)//2));d.text((j*320+12,8),f'Alert saber | {v} | {(f-1)/40:.2f}s',fill='#262522')
 clip.append(row.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
 p=oldO/'review/right'/f'p{f:03d}.png';assert sha(p)==oldreceipt['native_png_sha256'][str(p)]
 pair=Image.new('RGB',(1080,570),'#f0ece4');d=ImageDraw.Draw(pair)
 for j,(label,p) in enumerate([('Approved relaxed idle',p),('Attentive / selected idle',O/'review/right'/f'p{f:03d}.png')]):pair.paste(native(p),(j*540,30));d.text((j*540+12,8),label,fill='#262522')
 compare.append(pair.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
outputs=[]
for name,seq in [('mameluke_alert_saber_r78.gif',clip),('mameluke_relaxed_vs_alert_r78.gif',compare)]:
 p=H/name;seq[0].save(p,save_all=True,append_images=seq[1:],duration=50,loop=0,optimize=True);im=Image.open(p);duration=0
 for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
 assert im.n_frames==72 and duration==3600 and p.stat().st_size<5_000_000
 for i in [0,36,71]:im.seek(i);im.convert('RGB').save(H/(p.stem+f'_frame{i:02d}.png'))
 outputs.append({'file':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'duration_ms':duration,'frames':im.n_frames,'resolution':list(im.size)})
for v in views:
 for offset in range(0,72,24):
  sheet=Image.new('RGB',(1080,1770),'#f0ece4');d=ImageDraw.Draw(sheet)
  for j,f in enumerate(frames[offset:offset+24]):
   xx=j%4*270;yy=j//4*295;sheet.paste(native(O/'review'/v/f'p{f:03d}.png').resize((270,270),Image.Resampling.LANCZOS),(xx,yy+25));d.text((xx+8,yy+7),f'{v} f{f} {(f-1)/40:.2f}s',fill='#262522')
  p=H/f'inspect_{v}_{offset//24+1}.jpg';sheet.save(p,quality=93);sheets.append(str(p))
(H/'media_receipt.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'outputs':outputs,'inspection_sheets':sheets,'native_png_sha256':hashes,'framing_checks':edge,'operations':'Actual production Cycles frames; fixed crop/shared scale, labels and GIF quantization. Comparison uses hashed approved source PNGs at identical side camera/phase. No AI painting.','author_review':'pending','installed':False},indent=2),encoding='utf-8');print('Full alert loop / relaxed comparison assembled',[(Path(r['file']).name,r['bytes']) for r in outputs])
