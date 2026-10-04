"""Compose the entire native 0.8 second walk; no speed-adjusted preview."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;BG=(28,30,34)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def tile(p,size):
 im=Image.open(p).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
 out=Image.new('RGB',size,BG);out.paste(im,((size[0]-im.width)//2,(size[1]-im.height)//2),im);return out
media={}
for view in ['quarter','side']:
 pics=[tile(H/'frames'/view/f'p{k:02d}.png',(640,640)) for k in range(32)]
 atlas=Image.new('RGB',(640,640*32))
 for i,p in enumerate(pics):atlas.paste(p,(0,640*i))
 palette=atlas.quantize(colors=256)
 frames=[p.quantize(palette=palette,dither=Image.Dither.NONE) for p in pics]
 path=H/f'walk_{view}.gif'
 frames[0].save(path,save_all=True,append_images=frames[1:],duration=[20,30]*16,loop=0,disposal=2,optimize=True)
 with Image.open(path) as im:
  times=[]
  for i in range(im.n_frames):im.seek(i);times.append(im.info['duration'])
  assert im.n_frames==32 and sum(times)==800
  media[path.name]={'frames':32,'duration_ms':800,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
 for page in range(2):
  sheet=Image.new('RGB',(4*300,4*325),BG);d=ImageDraw.Draw(sheet)
  for i,k in enumerate(range(page*16,(page+1)*16)):
   x=i%4*300;y=i//4*325;sheet.paste(tile(H/'frames'/view/f'p{k:02d}.png',(300,300)),(x,y))
   d.text((x+8,y+301),f'{k:02d} / {k/40:.3f}s',font=font,fill='white')
  sheet.save(H/f'qa_{view}_{page+1}.jpg',quality=94,subsampling=0)
(H/'media_receipt.json').write_text(json.dumps(media,indent=2))
print('Complete native walk composed at 0.8 seconds from 32 phases.')
