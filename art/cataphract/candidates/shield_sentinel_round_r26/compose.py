"""Layout only. All art pixels come from the recorded 3D renders."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_sentinel_round_r26'
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22);titlefont=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',32)
names={'chi_rho':'Chi Rho','flower_border':'Floral border','crescent_star':'Crescent and star','tetragrammatic_cross':'Cross and four Bs','four_discs_cross':'Cross and four discs','scalloped_star':'Scalloped star','diamond_ring':'Diamond ring','chevrons_white':'White chevrons','chevrons_gold':'Golden chevrons','diagonal_white':'White diagonal stripes','diagonal_gold':'Golden diagonal stripes','chi_rho_gold':'Chi Rho','cross_bs_gold':'Cross and four Bs','four_discs_gold':'Cross and four discs'}
def sheet(rows,path,title,subtitle,cell=(390,500),cols=4):
 w,h=cell;canvas=Image.new('RGB',(cols*w+40,((len(rows)+cols-1)//cols)*h+110),(37,40,46));draw=ImageDraw.Draw(canvas)
 draw.text((22,15),title,font=titlefont,fill=(235,233,226));draw.text((22,59),subtitle,font=font,fill=(176,181,190))
 for i,(rec,label) in enumerate(rows):
  p=R/rec['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['sha256'];im=Image.open(p).convert('RGBA');im.thumbnail((w-18,h-45),Image.Resampling.LANCZOS)
  x=20+(i%cols)*w;y=100+(i//cols)*h;canvas.paste(im,(x+(w-im.width)//2,y),im);draw.text((x+12,y+h-36),label,font=font,fill=(232,231,224))
 canvas.save(OUT/path)
roundviews=json.loads((OUT/'media_receipt.json').read_text())['views'];kiteviews=json.loads((OUT/'kite_media_receipt.json').read_text())['views'] if (OUT/'kite_media_receipt.json').exists() else []
sheet([(v,names[v['pattern']]) for v in roundviews if v['view']=='mounted'],'round_mounted.png','Cataphract — Sentinel round shields','Seven approved Sentinel paint styles; mounted fitting preview')
sheet([(v,names[v['pattern']]) for v in roundviews if v['view']=='detail'],'round_details.png','Round shields — rider close-ups','Original shield surface, fixed artwork and team field preserved',cell=(390,480))
for shape,title in [('long_kite','Triangular kite shields'),('almond_kite','Almond kite shields')]:
 if kiteviews:sheet([(v,names[v['key'].split('/')[1]]) for v in kiteviews if v['shape']==shape],shape+'_mounted.png','Cataphract — '+title,'Seven approved paint styles; identical rider, horse and camera')
sheet([(v,v['view'].capitalize()) for v in roundviews if v['view'] in ['front','right','back','left']],'round_fit_angles.png','Round shield — mounted fit','Four orbital views; actor and arm pose unchanged')
print('Created mounted round, detail and four-angle sheets'+(' plus both kite sheets.' if kiteviews else '. Kite renders pending.'))
