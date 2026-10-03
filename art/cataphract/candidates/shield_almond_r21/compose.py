import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_almond_r21';F=OUT/'frames'
rec=json.loads((OUT/'media_receipt.json').read_text())
for v in rec['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20);bg=(44,46,49)
names=[]
def sheet(name,title,items,cols=3,cell=(390,620)):
 rows=(len(items)+cols-1)//cols;cw,ch=cell;im=Image.new('RGB',(cols*cw+20,rows*ch+80),bg);d=ImageDraw.Draw(im);d.text((20,12),title,font=font,fill='white')
 for i,(path,label) in enumerate(items):
  x=10+(i%cols)*cw;y=55+(i//cols)*ch;d.text((x+8,y),label,font=small,fill='white');p=Image.open(path).convert('RGBA');p.thumbnail((cw-15,ch-40),Image.Resampling.LANCZOS);im.paste(p,(x+(cw-p.width)//2,y+32+(ch-40-p.height)//2),p)
 im.save(OUT/name,quality=94);names.append(name)
options=[('chevrons','white','White chevrons'),('chevrons','gold','Gold chevrons'),('diagonal','white','White diagonals'),('diagonal','gold','Gold diagonals'),('chi_rho','gold','Chi-Rho'),('cross_bs','gold','Cross and four Bs')]
sheet('almond_six_designs_r21.jpg','Cataphract / rounded kite shield / same height',[(F/f'{p}_{c}_red.png',label) for p,c,label in options])
sheet('almond_emblems_red_blue_r21.jpg','Cataphract / kite emblems and team colours',[(F/f'{p}_gold_{t}.png',label+' / '+t) for p,label in [('chi_rho','Chi-Rho'),('cross_bs','Cross and four Bs')] for t in ['red','blue']],2,(490,710))
sheet('almond_mounted_r21.jpg','Cataphract / fitted kite shield / unchanged rider pose',[(F/f'mounted_{label}.png',label.capitalize()) for label in ['front','right','back','left']],2,(570,710))
(OUT/'composed_media.json').write_text(json.dumps({'images':{n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in names}},indent=2))
