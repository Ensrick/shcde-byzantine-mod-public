"""Assemble unchanged Cycles render pixels into a review package."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/barding_r3'
BEFORE=R/'art/cataphract/review/barding_r2';BG=(43,45,49)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
LABEL={3:'Front',2:'Front right',1:'Right',0:'Rear right',7:'Rear',6:'Rear left',5:'Left',4:'Front left'}
def tile(path,label,size=480):
 with Image.open(path) as raw:
  im=raw.convert('RGBA');box=im.getchannel('A').getbbox();assert box,path
  if path.stem.startswith(('fit_','idle_','after_')):
   assert min(box[:2])>0 and max(box[2:])<640,(path,box)
  bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im)
  out=Image.new('RGB',(size,size+34),BG)
  out.paste(bg.convert('RGB').resize((size,size),Image.Resampling.LANCZOS))
  ImageDraw.Draw(out).text((12,size+4),label,font=FONT,fill='white')
 return out
def main():
 manifest=json.loads((OUT/'manifest.json').read_text())
 assert manifest['unit_fingerprint']==json.loads((BEFORE/'manifest.json').read_text())['physics']['source_fingerprint'],'Comparison source differs'
 compare=Image.new('RGB',(1200,2*634),BG)
 for row,f in enumerate((5,7)):
  for col,(path,label) in enumerate(((BEFORE/f'frames/after_f{f}.png','Previous coverage'),(OUT/f'frames/fit_f{f}.png','Full rump, neck and head'))):
   compare.paste(tile(path,label+' — '+LABEL[f],600),(col*600,row*634))
 compare.save(OUT/'cataphract_full_barding_comparison_r3.jpg',quality=94)
 for filename,items in (
  ('cataphract_tail_split_r3.jpg',[(f'rear_clear_f{f}',f'{LABEL[f]} — rider hidden to show fit') for f in (7,6)]),
  ('cataphract_head_neck_r3.jpg',[(f'head_clear_f{f}',f'{LABEL[f]} — fitted neck / eye opening') for f in (5,3)])):
  sheet=Image.new('RGB',(1280,674),BG)
  for k,(name,label) in enumerate(items):sheet.paste(tile(OUT/f'frames/{name}.png',label,640),(k*640,0))
  sheet.save(OUT/filename,quality=94)
 if all((OUT/f'frames/fit_f{f}.png').exists() for f in range(8)):
  sheet=Image.new('RGB',(4*480,2*514),BG)
  for k,f in enumerate((3,2,1,0,7,6,5,4)):sheet.paste(tile(OUT/f'frames/fit_f{f}.png',LABEL[f]),((k%4)*480,(k//4)*514))
  sheet.save(OUT/'cataphract_full_barding_all_angles_r3.jpg',quality=94)
 if (OUT/'frames/idle_12_f6.png').exists():
  frames=[tile(OUT/f'frames/idle_{p:02d}_f6.png','Fit check — source horse idle',600) for p in range(1,13)]
  gif=OUT/'cataphract_full_barding_idle_r3.gif'
  frames[0].save(gif,save_all=True,append_images=frames[1:],duration=150,loop=0,optimize=False,disposal=2)
  with Image.open(gif) as im:
   assert im.n_frames==12
   duration=0
   for i in range(12):im.seek(i);duration+=im.info['duration']
   assert duration==1800
 receipt={'outputs':{p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in OUT.iterdir() if p.suffix in ('.jpg','.gif','.png')},
          'composer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'author_review':'pending','motion':'source horse skinning; R3 cloth not baked'}
 (OUT/'review_receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
