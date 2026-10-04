from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
import sys,json
HERE=Path(__file__).resolve().parent;DATA=Path(json.loads((HERE/'manifest.json').read_text())['raw_render_root']);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
mode=sys.argv[1];views=sys.argv[2:] or ['quarter','throw_side','side']
for view in views:
 paths=sorted((DATA/'frames'/view).glob('p*.png')) if mode=='proof' else [DATA/'frames'/view/f'p{f:03d}.png' for f in range(1,97,2)];frames=[]
 for p in paths:
  im=Image.open(p).convert('RGBA');rgb=Image.new('RGB',im.size,(35,35,35));rgb.paste(im,mask=im.getchannel('A'));out=Image.new('RGB',(512,540),(35,35,35));out.paste(rgb,(0,28));ImageDraw.Draw(out).text((8,4),f'Vanguard / {view.replace("_"," ")} / frame {int(p.stem[1:])}',font=font,fill='white');frames.append(out)
 if mode=='proof':
  sheet=Image.new('RGB',(512*3,540*((len(frames)+2)//3)),(35,35,35))
  for i,im in enumerate(frames):sheet.paste(im,(i%3*512,i//3*540))
  sheet.save(HERE/f'proof_{view}.jpg',quality=95)
 else:
  expected=list(range(1,97,2));assert [int(p.stem[1:]) for p in paths]==expected
  atlas=Image.new('RGB',(512*8,540*6),(35,35,35))
  for i,im in enumerate(frames):atlas.paste(im,(i%8*512,i//8*540))
  palette=atlas.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE);images=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames];dest=HERE/f'vanguard_backstep_throw_{view}.gif'
  images[0].save(dest,save_all=True,append_images=images[1:],duration=50,loop=0,disposal=2,optimize=False,palette=palette.getpalette())
  decoded=Image.open(dest);assert decoded.n_frames==48
  for i,im in enumerate(images):
   decoded.seek(i);assert decoded.info['duration']==50;assert ImageChops.difference(decoded.convert('RGB'),im.convert('RGB')).getbbox() is None
  for band in range(6):
   sheet=Image.new('RGB',(1024,540),(35,35,35))
   for j in range(8):sheet.paste(frames[band*8+j].resize((256,270)),(j%4*256,j//4*270))
   sheet.save(HERE/f'qa_{view}_{band+1}.jpg',quality=95)
  print(view,'48 frames / 2400ms / decoded pixels checked')
