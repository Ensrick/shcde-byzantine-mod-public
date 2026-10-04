"""Matched camera proofs and native-time complete review; no pixel art edits."""
import json,sys,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());root=Path(m['raw_render_root']);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def panel(path,label,crop=None):
 im=Image.open(path).convert('RGBA')
 if crop:im=im.crop(crop)
 rgb=Image.new('RGB',im.size,(35,35,35));rgb.paste(im,mask=im.getchannel('A'));out=Image.new('RGB',(im.width,im.height+30),(35,35,35));out.paste(rgb,(0,30));ImageDraw.Draw(out).text((10,4),label,font=font,fill='white');return out
if len(sys.argv)==1 or sys.argv[1]=='proof':
 before=json.loads((HERE/'before_inspection_receipt.json').read_text());after=json.loads((HERE/'after_inspection_receipt.json').read_text());assert after['sha256']==m['sha256']
 for view in ('front','contact'):
  a=next(r for r in before['renders'] if r['view']==view and r['frame']==58);b=next(r for r in after['renders'] if r['view']==view and r['frame']==58);assert a['camera']==b['camera'] and a['focus']==b['focus']
  crop=(390,290,768,710) if view=='contact' else None
  panels=[panel(root/'inspection'/f'{label}_{view}_058.png',text,crop) for label,text in [('before','Before: wrist folds back'),('after','R85: hand follows forearm')]]
  dest=Image.new('RGB',(sum(i.width for i in panels),panels[0].height),(35,35,35));dest.paste(panels[0],(0,0));dest.paste(panels[1],(panels[0].width,0));dest.save(HERE/f'wrist_{view}_before_after.png')
else:
 for view in sys.argv[2:] or ('shield_grip','throw_side'):
  r=json.loads((HERE/f'{view}_camera_receipt.json').read_text());assert r['scene_sha256']==m['sha256'];frames=[panel(Path(r['render_root'])/f'p{f:03d}.png',f'Vanguard R85 / {view.replace("_"," ")} / frame {f}') for f in r['frames']]
  palette_atlas=Image.new('RGB',(512*8,542*math.ceil(len(frames)/8)),(35,35,35))
  for i,im in enumerate(frames):palette_atlas.paste(im,(i%8*512,i//8*542))
  palette=palette_atlas.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE);quant=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames];out=HERE/f'vanguard_{view}_r85.gif';quant[0].save(out,save_all=True,append_images=quant[1:],duration=50,loop=0,disposal=2,optimize=False,palette=palette.getpalette())
  decoded=Image.open(out);assert decoded.n_frames==60
  for i,q in enumerate(quant):decoded.seek(i);assert decoded.info['duration']==50 and ImageChops.difference(decoded.convert('RGB'),q.convert('RGB')).getbbox() is None
  for band in range(math.ceil(len(frames)/8)):
   sheet=Image.new('RGB',(1024,542),(35,35,35))
   for j in range(8):
    i=band*8+j
    if i<len(frames):sheet.paste(frames[i].resize((256,271)),(j%4*256,j//4*271))
   sheet.save(HERE/f'qa_{view}_{band+1}.jpg',quality=95)
  print('R85 GIF checked',view,60,'frames / 3000ms')
