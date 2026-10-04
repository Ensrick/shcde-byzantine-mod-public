"""Native-speed GIF: 40fps through throw, 20fps during unchanged entry/recovery."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
import sys,json,math
HERE=Path(__file__).resolve().parent;DATA=Path(json.loads((HERE/'manifest.json').read_text())['raw_render_root'])
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
views=sys.argv[2:] or ['quarter','throw_side']
expected=sorted(set(range(1,97,2)) | set(range(38,67)))
ticks=[int((f-1)*2.5)*10 for f in expected]+[2400]
durations=[b-a for a,b in zip(ticks,ticks[1:])];assert sum(durations)==2400
for view in views:
 receipt=json.loads((HERE/f'{view}_camera_receipt.json').read_text());assert [b['frame'] for b in receipt['bounds']]==expected
 frames=[]
 for f in expected:
  im=Image.open(DATA/'frames'/view/f'p{f:03d}.png').convert('RGBA');rgb=Image.new('RGB',im.size,(35,35,35));rgb.paste(im,mask=im.getchannel('A'))
  out=Image.new('RGB',(512,540),(35,35,35));out.paste(rgb,(0,28));ImageDraw.Draw(out).text((8,4),f'Vanguard R83 / {view.replace("_"," ")} / frame {f}',font=font,fill='white');frames.append(out)
 atlas=Image.new('RGB',(512*8,540*math.ceil(len(frames)/8)),(35,35,35))
 for i,im in enumerate(frames):atlas.paste(im,(i%8*512,i//8*540))
 palette=atlas.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE)
 images=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames];dest=HERE/f'vanguard_accelerating_throw_{view}.gif'
 images[0].save(dest,save_all=True,append_images=images[1:],duration=durations,loop=0,disposal=2,optimize=False,palette=palette.getpalette())
 decoded=Image.open(dest);assert decoded.n_frames==len(expected)
 for i,im in enumerate(images):
  decoded.seek(i);assert decoded.info['duration']==durations[i];assert ImageChops.difference(decoded.convert('RGB'),im.convert('RGB')).getbbox() is None
 for band in range(math.ceil(len(frames)/8)):
  sheet=Image.new('RGB',(1024,540),(35,35,35))
  for j in range(8):
   i=band*8+j
   if i<len(frames):sheet.paste(frames[i].resize((256,270)),(j%4*256,j//4*270))
  sheet.save(HERE/f'qa_{view}_{band+1}.jpg',quality=95)
 print(view,len(expected),'frames / 2400ms / decoded pixels and varying native-speed timing checked')
