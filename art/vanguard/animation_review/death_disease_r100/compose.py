"""R100 GIFs and phase sheets from real Blender frames; no generated or edited character pixels."""
import json,sys,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
HERE=Path(__file__).resolve().parent;kit='javelin3' if 'javelin3' in sys.argv else 'sword';prefix='javelin3_' if kit=='javelin3' else '';m=json.loads((HERE/f'manifest_{kit}.json').read_text());font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
out=Path(m['raw_render_root'])/'review';out.mkdir(exist_ok=True)
probe='probe' in sys.argv
for view in ('front_quarter','side','rear_quarter'):
 r=json.loads((HERE/f'{prefix}{view}_{"probe_" if probe else ""}receipt.json').read_text());assert r['sha256']==m['sha256'];frames=[]
 for idx in r['indices']:
  im=Image.open(Path(r['render_root'])/f'p{idx:02d}.png').convert('RGBA');panel=Image.new('RGB',(480,510),(34,34,34));panel.paste(im,(0,30),im.getchannel('A'));ImageDraw.Draw(panel).text((10,6),f'Vanguard {kit} disease R100 / {view} / {idx+1}',fill='white',font=font);frames.append(panel)
 sheet=Image.new('RGB',(480*len(frames),510),(34,34,34))
 for i,im in enumerate(frames):sheet.paste(im,(480*i,0))
 if probe:sheet.resize((1440,round(510*1440/sheet.width))).save(out/f'probe_{view}.jpg',quality=95);continue
 palette=sheet.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE);qs=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
 # Native phase 24 holds for four entries. GIF's 10ms ticks add at most 5ms rounding.
 duration=[80 if i%2==0 else 70 for i in range(23)]+[300+1000]
 dest=out/f'vanguard_{prefix}disease_death_{view}_r100.gif';qs[0].save(dest,save_all=True,append_images=qs[1:],duration=duration,loop=0,disposal=2,optimize=False,palette=palette.getpalette())
 gif=Image.open(dest);assert gif.n_frames==24
 for i,q in enumerate(qs):gif.seek(i);assert gif.info['duration']==duration[i];assert ImageChops.difference(gif.convert('RGB'),q.convert('RGB')).getbbox() is None
 for b in range(3):
  tile=Image.new('RGB',(960,510),(34,34,34))
  for j in range(8):tile.paste(frames[b*8+j].resize((240,255)),(j%4*240,j//4*255))
  tile.save(out/f'qa_{view}_{b+1}.jpg',quality=95)
 print(view,'24 decoded phases, 3030ms including native final hold and 1s review hold')
