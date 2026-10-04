"""Full-cycle, actual native phase holds and decoded pixel/timing review proof."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1]
sys.path.insert(0,str(HOP/'review/tools'));from atlas_gif import tinted,TEAMS,with_bands
RAW=HERE/'out/review';OUT=HOP/'review/dig_back_fix_r1_2026-10-03';OUT.mkdir(parents=True,exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15);report={'status':'candidate pending author review; not installed','movies':{},'sheets':[],'source_scene':'actions/dig_back_fix_r1/out/hoplite_dig_back_fix_r1.blend'}
def tile(variant,view,phase):
 b=Image.open(RAW/f'{variant}_{view}_p{phase:02d}_beauty.png');m=Image.open(RAW/f'{variant}_{view}_p{phase:02d}_mask.png')
 box=b.getchannel('A').getbbox();assert box and 0<box[0] and 0<box[1] and box[2]<b.width and box[3]<b.height,f'Clipped {variant} {view} {phase}'
 return tinted(b,m,TEAMS['red'])
def movie(name,panels,phases,title):
 frames=[]
 for phase in phases:
  im=Image.new('RGB',(384*len(panels),384))
  for j,(variant,view,label) in enumerate(panels):
   t=tile(variant,view,phase);ImageDraw.Draw(t).text((5,5),f'{label} | phase {phase}',font=font,fill='white');im.paste(t,(384*j,0))
  frames.append(with_bands(im,title,'15 x 100 ms native phases | full loop | review candidate'))
 atlas=Image.new('RGB',(frames[0].width,frames[0].height*len(frames)))
 for i,f in enumerate(frames):atlas.paste(f,(0,i*f.height))
 palette=atlas.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE)
 q=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames];path=OUT/name
 q[0].save(path,save_all=True,append_images=q[1:],duration=[100]*len(q),loop=0,disposal=2,optimize=False,palette=palette.getpalette())
 with Image.open(path) as decoded:
  elapsed=0
  for i in range(decoded.n_frames):
   decoded.seek(i);assert ImageChops.difference(decoded.convert('RGB'),q[elapsed//100].convert('RGB')).getbbox() is None;elapsed+=decoded.info['duration']
  assert elapsed==1500
 assert path.stat().st_size<4.5e6
 report['movies'][name]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'duration_ms':elapsed,'phase_order':phases,'decoded_pixels_verified':True,'bytes':path.stat().st_size}
movie('hoplite_dig_r1.gif',[('candidate','game','Game angle'),('candidate','side','True side')],list(range(1,16)),'Hoplite dig R1 | forward knee + shield fixed to torso')
movie('hoplite_fill_r1.gif',[('candidate','game','Game angle'),('candidate','side','True side')],list(range(15,0,-1)),'Hoplite fill R1 | same corrected motion, reversed')
movie('hoplite_dig_rear_r1.gif',[('candidate','rear','Back attachment')],list(range(1,16)),'Hoplite dig R1 | shield follows torso')
movie('hoplite_dig_before_after_r1.gif',[('before','side','Installed source'),('candidate','side','Correction')],list(range(1,16)),'Hoplite digging | matched before / after')
for view in ('game','side','rear'):
 sheet=Image.new('RGB',(384*3,410*5),(58,60,63))
 for p in range(1,16):
  t=tile('candidate',view,p);x=((p-1)%3)*384;y=((p-1)//3)*410;sheet.paste(t,(x,y+26));ImageDraw.Draw(sheet).text((x+5,y+4),f'{view} | phase {p}',font=font,fill='white')
 path=OUT/f'all_phases_{view}.jpg';sheet.save(path,quality=94);report['sheets'].append(str(path))
proof=Image.new('RGB',(768,410),(58,60,63))
for j,var in enumerate(('before','candidate')):
 proof.paste(tile(var,'side',8),(384*j,26));ImageDraw.Draw(proof).text((384*j+5,4),f'{var} | lever phase 8',font=font,fill='white')
proof.save(OUT/'knee_shield_before_after.png');(OUT/'review_receipt.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report['movies'],indent=2))
