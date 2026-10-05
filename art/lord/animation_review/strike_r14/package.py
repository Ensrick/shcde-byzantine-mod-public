"""Package actual frame renders as review sheets and multi-angle playback."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent;MODE=__import__('sys').argv[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
try:font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
except OSError:font=ImageFont.load_default()
receipt_path=ROOT/('stills_receipt.json' if MODE=='stills' else ('render_full_receipt.json' if (ROOT/'render_full_receipt.json').exists() else 'render_receipt.json'))
receipt=json.loads(receipt_path.read_text());folder=ROOT/('stills' if MODE=='stills' else 'frames')
assert sha(ROOT/'Lord_R14_Descending_Strike_Backstep.blend')==receipt['scene_sha256']
def image(name,f):
 p=folder/(name+f'_{f:03d}.png');assert sha(p)==receipt['images'][name][str(f)]
 return Image.open(p).convert('RGB')
views=list(receipt['images']);times=receipt['frame_samples'];w,h=image('front',times[0]).size
if MODE=='stills':
 for name in views:
  out=Image.new('RGB',(w*len(times),h+30),(26,29,33));draw=ImageDraw.Draw(out)
  for i,f in enumerate(times):out.paste(image(name,f),(i*w,30));draw.text((i*w+10,7),f'{name}  f{f}  {f/30:.2f}s',font=font,fill=(230,230,230))
  out.save(ROOT/(name+'_phases.jpg'),quality=93)
else:
 frames=[]
 for f in times:
  out=Image.new('RGB',(w*3,h+32),(26,29,33));draw=ImageDraw.Draw(out)
  for i,name in enumerate(views):out.paste(image(name,f),(i*w,32));draw.text((i*w+10,8),f'{name}   {f/30:.2f}s',font=font,fill=(230,230,230))
  frames.append(out)
 # Holds separate repeated audition segments; no return-to-ready is authored.
 duration=[int(round((i+1)*100/30)*10-round(i*100/30)*10) if len(times)==45 else 70 for i in range(len(frames))];duration[0]=350;duration[-1]=750
 frames[0].save(ROOT/'strike_multiview.gif',save_all=True,append_images=frames[1:],duration=duration,loop=0,optimize=False)
 for name in views:
  pics=[image(name,f) for f in times];pics[0].save(ROOT/(name+'_strike.gif'),save_all=True,append_images=pics[1:],duration=duration,loop=0,optimize=False)
 for name in views:
  for start in range(0,len(times),15):
   subset=times[start:start+15];sheet=Image.new('RGB',(w*5,(h+26)*3),(26,29,33));d=ImageDraw.Draw(sheet)
   for i,f in enumerate(subset):x=i%5*w;y=i//5*(h+26);sheet.paste(image(name,f),(x,y+26));d.text((x+8,y+4),f'frame {f}',font=font,fill=(230,230,230))
   sheet.save(ROOT/f'{name}_sequence_{start:02d}.jpg',quality=92)
 reverse=json.loads((ROOT/'reverse_receipt.json').read_text());assert reverse['scene_sha256']==receipt['scene_sha256']
 sheet=Image.new('RGB',(480*4,670*2),(26,29,33));d=ImageDraw.Draw(sheet)
 for row,name in enumerate(['left','back']):
  for col,f in enumerate([0,20,36,44]):
   p=ROOT/'reverse'/f'{name}_{f:03d}.png';assert sha(p)==reverse['images'][name][str(f)]
   sheet.paste(Image.open(p).convert('RGB'),(col*480,row*670+30));d.text((col*480+8,row*670+5),f'{name} frame {f}',font=font,fill=(230,230,230))
 sheet.save(ROOT/'reverse_phases.jpg',quality=93)
 (ROOT/'package_receipt.json').write_text(json.dumps({'scene_sha256':receipt['scene_sha256'],'render_receipt_sha256':sha(receipt_path),'package_script_sha256':sha(Path(__file__)),'frames':times,'gif_durations_ms':duration,'outputs':{p.name:sha(p) for p in ROOT.glob('*strike*.gif')}},indent=2))
 print(ROOT/'strike_multiview.gif')
