"""Package actual multiview renders with truthful review labels."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
ROOT=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((ROOT/'render_receipt.json').read_text());assert sha(ROOT/'Lord_R17_Coupled_Attack_UNAPPROVED.blend')==r['scene_sha256']
v=json.loads((ROOT/'verification.json').read_text()) if (ROOT/'verification.json').exists() else {}
assert not v or v['candidate_sha256']==r['scene_sha256']
label='R17 attack trial — author review pending'
if not v.get('passed_measured_subset'):label+=' — mechanical checks pending/failed'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)
def load(name,f):
 p=ROOT/'frames'/f'{name}_{f:03d}.png';assert sha(p)==r['images'][name][str(f)]
 return Image.open(p).convert('RGB')
views=list(r['images']);times=r['frame_samples'];w,h=load(views[0],times[0]).size;frames=[]
for f in times:
 out=Image.new('RGB',(w*len(views),h+54),(29,31,34));d=ImageDraw.Draw(out);d.text((8,4),label,font=font,fill=(255,212,156))
 for i,name in enumerate(views):out.paste(load(name,f),(i*w,54));d.text((i*w+8,30),f'{name} — frame {f}',font=font,fill='white')
 frames.append(out)
durations=[100]*len(frames);durations[0]=350;durations[-1]=700
outDir=ROOT/'review';outDir.mkdir(exist_ok=True)
frames[0].save(outDir/'attack_multiview.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=False)
for name in views:
 for start in range(0,len(times),15):
  subset=times[start:start+15];sheet=Image.new('RGB',(w*5,(h+26)*3),(29,31,34));d=ImageDraw.Draw(sheet)
  for i,f in enumerate(subset):x=i%5*w;y=i//5*(h+26);sheet.paste(load(name,f),(x,y+26));d.text((x+8,y+4),f'{name} — {f}',font=font,fill='white')
  sheet.save(outDir/f'{name}_{start:02d}.jpg',quality=94)
(outDir/'receipt.json').write_text(json.dumps({'candidate_sha256':r['scene_sha256'],'label':label,'fps':30,'every_nth_frame':3,'playback_speed':1,'endpoint_holds_ms':[350,700],'gif_sha256':sha(outDir/'attack_multiview.gif'),'author_approval':False},indent=2))
print(outDir/'attack_multiview.gif')
