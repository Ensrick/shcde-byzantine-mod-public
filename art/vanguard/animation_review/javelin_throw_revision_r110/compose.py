"""Compose and independently decode complete two-and-a-half-second review GIFs."""
import json,sys,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17);out=Path(m['raw_render_root'])/'review';out.mkdir(parents=True,exist_ok=True)
args=sys.argv[1:];probe='probe' in args;views=[v for v in args if v!='probe'] or ['front_quarter','side','rear_quarter','sword_side','game']
for view in views:
 r=json.loads((HERE/f'{view}_{"probe_" if probe else ""}receipt.json').read_text());assert r['sha256']==m['sha256'];frames=[]
 for f in r['frames']:
  im=Image.open(Path(r['render_root'])/f'p{f:03d}.png').convert('RGBA');panel=Image.new('RGB',(512,542),(35,35,35));panel.paste(im,(0,30),im.getchannel('A'));ImageDraw.Draw(panel).text((10,5),f'Vanguard throw / {view} / R110 frame {f}',fill='white',font=font);frames.append(panel)
 if probe:
  sheet=Image.new('RGB',(2048,1084),(35,35,35))
  for i,im in enumerate(frames):sheet.paste(im,(i%4*512,i//4*542))
  sheet.save(out/f'proof_{view}.jpg',quality=95);continue
 assert len(frames)==50;atlas=Image.new('RGB',(4096,542*8),(35,35,35))
 for i,im in enumerate(frames):atlas.paste(im,(i%8*512,i//8*542))
 palette=atlas.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE);qs=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames];duration=[50]*50
 dest=out/f'vanguard_javelin_throw_{view}_r110.gif';qs[0].save(dest,save_all=True,append_images=qs[1:],duration=duration,loop=0,disposal=2,optimize=False,palette=palette.getpalette());gif=Image.open(dest);assert gif.n_frames==50
 for i,q in enumerate(qs):gif.seek(i);assert gif.info['duration']==50;assert ImageChops.difference(gif.convert('RGB'),q.convert('RGB')).getbbox() is None
 for band in range(2):
  sheet=Image.new('RGB',(1280,1626),(35,35,35))
  for i,im in enumerate(frames[band*25:(band+1)*25]):sheet.paste(im.resize((256,271)),(i%5*256,i//5*271))
  sheet.save(out/f'all_phases_{view}_{band+1}.jpg',quality=95)
 print(view,'50 independently decoded phases, 2500ms')
