"""Contact sheets from actual 3D renders only."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_local_fillet_r31'
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22);bold=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',30)
rec=json.loads((OUT/'media_receipt.json').read_text());old=json.loads((R/'art/cataphract/review/shield_smooth_shoulder_r30/media_receipt.json').read_text())
names={'chevrons_white':'White chevrons','chevrons_gold':'Golden chevrons','diagonal_white':'White diagonal stripes','diagonal_gold':'Golden diagonal stripes','chi_rho_gold':'Chi Rho','cross_bs_gold':'Cross and four Bs','four_discs_gold':'Cross and four discs'}
def sheet(items,title,path,cols=4,cell=(390,500)):
 w,h=cell;im=Image.new('RGB',(cols*w+40,((len(items)+cols-1)//cols)*h+90),(37,40,46));draw=ImageDraw.Draw(im);draw.text((20,20),title,font=bold,fill=(235,234,226))
 for i,(v,label) in enumerate(items):
  p=R/v['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==v['sha256'];tile=Image.open(p).convert('RGBA');tile.thumbnail((w-18,h-40),Image.Resampling.LANCZOS);x=20+i%cols*w;y=80+i//cols*h;im.paste(tile,(x+(w-tile.width)//2,y),tile);draw.text((x+10,y+h-34),label,font=font,fill=(232,230,225))
 im.save(OUT/path)
before=next(v for v in old['views'] if v['key']=='almond_kite/chi_rho_gold' and v['view']=='mounted');after=next(v for v in rec['views'] if v['key']=='almond_kite/chi_rho_gold' and v['view']=='mounted')
sheet([(before,'Previous broad rounding'),(after,'Corner-only rounding')],'Cataphract kite: localized corner','comparison.png',cols=2,cell=(520,640))
sheet([(v,names[v['key'].split('/')[1]]) for v in rec['views'] if v['view']=='mounted'],'Localized corner: all seven designs','variants.png')
sheet([(v,{'front':'Front','rear_shield':'Rear of shield','detail':'Close-up'}[v['view']]) for v in rec['views'] if v['view']!='mounted'],'Kite fitting — additional views','fit_angles.png',cols=3,cell=(400,520))
print('Created comparison, seven-design and attachment sheets.')

old29=json.loads((R/'art/cataphract/review/shield_straight_tip_r29/media_receipt.json').read_text())
get_detail=lambda data: next(v for v in data['views'] if v['key']=='almond_kite/chi_rho_gold' and v['view']=='detail')
sheet([(get_detail(old29),'Original hard corner'),(get_detail(old),'Previous broad rounding'),(get_detail(rec),'Localized corner fillet')],'Shield profile: close comparison','detail_comparison.png',cols=3,cell=(400,560))
