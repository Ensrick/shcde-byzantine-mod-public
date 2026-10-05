"""Package verified actual saved-scene renders; no generated/patched poses."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,sys
ROOT=Path(__file__).resolve().parent;mode=sys.argv[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((ROOT/('analytic_motion_stills_receipt.json' if mode=='stills' else 'analytic_motion_render_receipt.json')).read_text())
assert sha(ROOT/'Lord_R15_Analytic_Motion_Probe.blend')==receipt['scene_sha256']
folder=ROOT/('analytic_motion_stills' if mode=='stills' else 'analytic_motion_frames');out=ROOT/'analytic_motion_review';out.mkdir(exist_ok=True)
try:font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
except OSError:font=ImageFont.load_default()
def load(view,f):
 p=folder/f'{view}_{f:03d}.png';assert sha(p)==receipt['images'][view][str(f)];return Image.open(p).convert('RGB')
views=list(receipt['images']);times=receipt['frame_samples'];w,h=load(views[0],times[0]).size
if mode=='stills':
 for name in views:
  sheet=Image.new('RGB',(w*len(times),h+28),(26,29,33));draw=ImageDraw.Draw(sheet)
  for i,f in enumerate(times):sheet.paste(load(name,f),(i*w,28));draw.text((i*w+8,5),f'{name} — frame {f}',font=font,fill='white')
  sheet.save(out/f'{name}_phases.jpg',quality=94)
else:
 durations=[int(round((i+1)*100/30)*10-round(i*100/30)*10) for i in range(len(times))];durations[0]=350;durations[-1]=750
 frames=[]
 for f in times:
  frame=Image.new('RGB',(w*len(views),h+28),(26,29,33));draw=ImageDraw.Draw(frame)
  for i,name in enumerate(views):frame.paste(load(name,f),(i*w,28));draw.text((i*w+8,5),f'{name} — {f/30:.2f}s',font=font,fill='white')
  frames.append(frame)
 frames[0].save(out/'downstroke_multiview.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=False)
 for name in views:
  pics=[load(name,f) for f in times];pics[0].save(out/f'{name}_downstroke.gif',save_all=True,append_images=pics[1:],duration=durations,loop=0,optimize=False)
  subset=list(range(0,45,3));sheet=Image.new('RGB',(w*5,(h+24)*3),(26,29,33));draw=ImageDraw.Draw(sheet)
  for i,f in enumerate(subset):x=(i%5)*w;y=(i//5)*(h+24);sheet.paste(load(name,f),(x,y+24));draw.text((x+8,y+3),f'frame {f}',font=font,fill='white')
  sheet.save(out/f'{name}_sequence.jpg',quality=93)
 (out/'package_receipt.json').write_text(json.dumps({'scene_sha256':receipt['scene_sha256'],'action':receipt['action'],'script_sha256':sha(Path(__file__)),'frames':times,'gif_durations_ms':durations,'scope':'directed downstroke, with audition holds; no recovery authored','outputs':{p.name:sha(p) for p in out.glob('*downstroke*.gif')}},indent=2))
print(out)
