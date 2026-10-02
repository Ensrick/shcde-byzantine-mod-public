"""Compose unedited Cycles renders, with honest native-cloth labels."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/varangian_torso_r1'
BG=(43,45,49);FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
LABEL={3:'Front',2:'Front right',1:'Right',0:'Rear right',7:'Rear',6:'Rear left',5:'Left',4:'Front left'}
def tile(path,label,size=480):
 with Image.open(path) as raw:
  im=raw.convert('RGBA');box=im.getchannel('A').getbbox();assert box,path
  if path.stem.startswith(('full_','idle_')):
   assert box[0]>0 and box[1]>0 and box[2]<640 and box[3]<640,(path,box)
  bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im)
  sheet=Image.new('RGB',(size,size+34),BG)
  sheet.paste(bg.convert('RGB').resize((size,size),Image.Resampling.LANCZOS))
  ImageDraw.Draw(sheet).text((12,size+4),label,font=FONT,fill='white')
  return sheet
def sheet(filename,items,cols,size):
 out=Image.new('RGB',(cols*size,((len(items)+cols-1)//cols)*(size+34)),BG)
 for i,(name,label) in enumerate(items):out.paste(tile(OUT/f'frames/{name}.png',label,size),((i%cols)*size,(i//cols)*(size+34)))
 out.save(OUT/filename,quality=94)
def main():
 sheet('cataphract_varangian_torso_r1.jpg',[(f'torso_f{f}',LABEL[f]) for f in (3,5,7,4)],2,640)
 if (OUT/'manifest.json').exists():
  sheet('cataphract_torso_cloak_all_angles_r1.jpg',[(f'full_f{f}',LABEL[f]) for f in (3,2,1,0,7,6,5,4)],4,480)
  sheet('cataphract_torso_cloak_comparison_r1.jpg',[(f'{prefix}torso_f{f}',label+' — '+LABEL[f]) for f in (3,7)
       for prefix,label in (('before_','Previous torso / Python cloak'),('','Varangian / Blender Cloth'))],2,640)
  sheet('cataphract_torso_team_red_blue_r1.jpg',[('team_red','Red team'),('team_blue','Blue team')],2,640)
  with Image.open(OUT/'frames/native_red.png') as raw:w,h=raw.size
  row_height=4*h+45;scale=Image.new('RGB',(5*w+80,2*row_height),BG);dr=ImageDraw.Draw(scale)
  for row,color in enumerate(('red','blue')):
   with Image.open(OUT/f'frames/native_{color}.png') as raw:
    im=raw.convert('RGBA');base=Image.new('RGBA',im.size,BG+(255,));base.alpha_composite(im)
    scale.paste(base.convert('RGB'),(20,40+row*row_height))
    scale.paste(base.convert('RGB').resize((im.width*4,im.height*4),Image.Resampling.NEAREST),(w+60,40+row*row_height))
    dr.text((20,10+row*row_height),color.title()+' — native',font=FONT,fill='white')
    dr.text((w+60,10+row*row_height),'4× pixel inspection / 57.37 px/m',font=FONT,fill='white')
  scale.save(OUT/'cataphract_native_scale_red_blue_r1.png')
  frames=[]
  for p in range(1,13):
   frame=Image.new('RGB',(960,514),BG)
   for col,f in enumerate((6,0)):frame.paste(tile(OUT/f'frames/idle_{p:02d}_f{f}.png',LABEL[f]+' — native Cloth',480),(col*480,0))
   frames.append(frame)
  gif=OUT/'cataphract_native_cloak_idle_r1.gif'
  frames[0].save(gif,save_all=True,append_images=frames[1:],duration=150,loop=0,optimize=False,disposal=2)
  with Image.open(gif) as im:
   assert im.n_frames==12;duration=0
   for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
   assert duration==1800
  assert gif.stat().st_size<5_000_000
 receipt={'outputs':{p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in OUT.iterdir() if p.suffix in ('.jpg','.gif','.png')},
          'author_review':'pending','installed':False,'composer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
 (OUT/'review_receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
