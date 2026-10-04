import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/teardrop_designs_r37';rec=json.loads((OUT/'manifest.json').read_text())
labels={'chevrons_white':'White chevrons','chevrons_gold':'Gold chevrons','diagonal_white':'White diagonal stripes','diagonal_gold':'Gold diagonal stripes','chi_rho_gold':'Chi Rho','cross_bs_gold':'Cross and four Bs','four_discs_gold':'Cross and four discs'}
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',21)
def sheet(role,name,cell):
 w,h=cell;im=Image.new('RGB',(4*w,2*h),(24,26,29));d=ImageDraw.Draw(im)
 for i,v in enumerate(rec['variants']):
  p=R/v[role];assert hashlib.sha256(p.read_bytes()).hexdigest()==v[role+'_sha256']
  tile=Image.open(p).convert('RGBA');tile.thumbnail((w-12,h-40),Image.Resampling.LANCZOS);x=i%4*w;y=i//4*h
  im.paste(tile,(x+(w-tile.width)//2,y+(h-40-tile.height)//2),tile);d.text((x+10,y+h-33),labels[v['key'].split('/')[1]],font=font,fill='white')
 im.save(OUT/name)
sheet('shield','designs.png',(350,460));sheet('mounted','mounted_designs.png',(340,420));print('R37 seven-design sheets saved')
