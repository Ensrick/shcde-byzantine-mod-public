"""Package failed-action diagnosis at 50 percent playback, labeled WIP."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
ROOT=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((ROOT/'diagnostic_render_receipt.json').read_text())
assert sha(ROOT/'Lord_R15_Refined_Downstroke.blend')==r['scene_sha256']
assert 'FAILED' in r['scope'] and r['known_failures']
out=ROOT/'diagnostic_review';out.mkdir(exist_ok=True)
try:font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)
except OSError:font=ImageFont.load_default()
views=list(r['images']);times=r['frame_samples']
def load(name,f):
 p=ROOT/'diagnostic_frames'/f'{name}_{f:03d}.png';assert sha(p)==r['images'][name][str(f)]
 return Image.open(p).convert('RGB')
w,h=load(views[0],0).size;frames=[]
for f in times:
 sheet=Image.new('RGB',(w*len(views),h+54),(29,31,34));d=ImageDraw.Draw(sheet)
 d.text((8,4),'WIP diagnostic — elbow transition / upper-arm armor fit unresolved — 50% playback',font=font,fill=(255,204,145))
 for i,name in enumerate(views):sheet.paste(load(name,f),(i*w,54));d.text((i*w+8,29),f'{name} — frame {f}',font=font,fill='white')
 frames.append(sheet)
durations=[int(round((i+1)*100/15)*10-round(i*100/15)*10) for i in range(len(times))]
durations[0]=350;durations[-1]=900
frames[0].save(out/'body_led_downstroke_WIP.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=False)
for name in views:
 subset=list(range(0,89,6));sheet=Image.new('RGB',(w*5,(h+26)*3),(29,31,34));d=ImageDraw.Draw(sheet)
 for i,f in enumerate(subset):
  x=(i%5)*w;y=(i//5)*(h+26);sheet.paste(load(name,f),(x,y+26));d.text((x+8,y+4),f'WIP — {name} — frame {f}',font=font,fill='white')
 sheet.save(out/f'{name}_sequence.jpg',quality=94)
(out/'receipt.json').write_text(json.dumps({'scene_sha256':r['scene_sha256'],'known_failures':r['known_failures'],'scope':r['scope'],'playback_speed':.5,'source_frame_count':len(times),'output_sha256':sha(out/'body_led_downstroke_WIP.gif')},indent=2))
print(out)
