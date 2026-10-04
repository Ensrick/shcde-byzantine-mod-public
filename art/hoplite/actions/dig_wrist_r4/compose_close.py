from pathlib import Path
import sys,json,hashlib
from PIL import Image,ImageDraw,ImageFont,ImageChops
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1];sys.path.insert(0,str(HOP/'review/tools'));from atlas_gif import tinted,TEAMS,with_bands
RAW=HERE/'out/close';OUT=HOP/'review/dig_wrist_r4_2026-10-03';OUT.mkdir(parents=True,exist_ok=True);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16);report={}
def tile(variant,view,p):
 return tinted(Image.open(RAW/f'{variant}_{view}_p{p:02}_beauty.png'),Image.open(RAW/f'{variant}_{view}_p{p:02}_mask.png'),TEAMS['red'])
for view in ('front','side'):
 frames=[]
 for p in range(1,16):
  im=Image.new('RGB',(1024,512))
  for j,var in enumerate(('before','candidate')):
   t=tile(var,view,p);ImageDraw.Draw(t).text((6,6),f'{var} | phase {p}',font=font,fill='white');im.paste(t,(512*j,0))
  frames.append(with_bands(im,'Hoplite dig R4 | right wrist close-up','Previous R3 / Candidate R4 | native 15 x 100ms | review pending'))
 atlas=Image.new('RGB',(frames[0].width,frames[0].height*15))
 for i,f in enumerate(frames):atlas.paste(f,(0,i*f.height))
 palette=atlas.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE);q=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames];path=OUT/f'wrist_{view}_comparison.gif';q[0].save(path,save_all=True,append_images=q[1:],duration=100,loop=0,disposal=2,optimize=False,palette=palette.getpalette())
 with Image.open(path) as decoded:
  assert decoded.n_frames==15
  for i in range(15):decoded.seek(i);assert decoded.info['duration']==100;assert ImageChops.difference(decoded.convert('RGB'),q[i].convert('RGB')).getbbox() is None
 report[view]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'decoded_pixels_verified':True,'phases':15,'duration_ms':1500,'camera_policy':'matched pose-relative wrist-centered camera; intentional close-up limb crops'}
 for a in (1,6,11):
  sheet=Image.new('RGB',(1024,538*5),(58,60,63))
  for p in range(a,a+5):
   for j,var in enumerate(('before','candidate')):
    y=(p-a)*538;sheet.paste(tile(var,view,p),(j*512,y+26));ImageDraw.Draw(sheet).text((j*512+5,y+4),f'{var} | {view} | phase {p}',font=font,fill='white')
  sheet.save(OUT/f'wrist_{view}_phases_{a}-{a+4}.jpg',quality=95)
(OUT/'close_receipt.json').write_text(json.dumps(report,indent=2)+'\n')
