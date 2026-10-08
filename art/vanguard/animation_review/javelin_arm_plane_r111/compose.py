"""Keep labelled fixed-camera comparisons and decode complete clips."""
import sys,json
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw,ImageChops
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());root=Path(m['raw_render_root'])/'review';root.mkdir(parents=True,exist_ok=True);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
mode=sys.argv[1];views=sys.argv[2:]
def panel(receipt,f,label):
 res=receipt['resolution'][0];im=Image.open(Path(receipt['render_root'])/f'p{f:03d}.png').convert('RGBA');p=Image.new('RGB',(res,res+32),(35,35,35));p.paste(im,(0,32),im.getchannel('A'));ImageDraw.Draw(p).text((8,5),f'{label} / frame {f}',font=font,fill='white');return p
for view in views:
 r=json.loads((HERE/f'{mode}_{view}_candidate_receipt.json').read_text());assert r['scene_sha256']==m['sha256']
 if mode=='proof':
  b=json.loads((HERE/f'{mode}_{view}_baseline_receipt.json').read_text())
  for k in range(2):
   sheet=Image.new('RGB',(1280,672*4),(35,35,35))
   for j,f in enumerate(r['frames'][k*4:k*4+4]):sheet.paste(panel(b,f,'R110 rejected'),(0,j*672));sheet.paste(panel(r,f,'R111 candidate'),(640,j*672))
   sheet.save(root/f'arm_comparison_{view}_{k+1}.jpg',quality=95)
  continue
 frames=[panel(r,f,'Vanguard throw R111') for f in r['frames']];assert len(frames)==50
 atlas=Image.new('RGB',(512*10,544*5))
 for i,im in enumerate(frames):atlas.paste(im,(i%10*512,i//10*544))
 palette=atlas.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE);qs=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames];dest=root/f'vanguard_throw_{view}_r111.gif';qs[0].save(dest,save_all=True,append_images=qs[1:],duration=[50]*50,loop=0,disposal=2,optimize=False,palette=palette.getpalette())
 gif=Image.open(dest);assert gif.n_frames==50
 for i,im in enumerate(qs):gif.seek(i);assert gif.info['duration']==50;assert ImageChops.difference(im.convert('RGB'),gif.convert('RGB')).getbbox() is None
 for band in range(2):
  sheet=Image.new('RGB',(1280,1360),(35,35,35))
  for i,im in enumerate(frames[band*25:(band+1)*25]):sheet.paste(im.resize((256,272)),(i%5*256,i//5*272))
  sheet.save(root/f'all_phases_{view}_{band+1}.jpg',quality=95)
 print(view,'all 50 GIF frames decoded at 50ms')
