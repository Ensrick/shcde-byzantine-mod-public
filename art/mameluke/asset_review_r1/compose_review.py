"""Package actual Cycles renders; no generated or substituted artwork."""
from pathlib import Path
import json,shutil
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parent;FRAMES=OUT/'_work/renders';BG=(44,47,52,255)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17);SMALL=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)
rows=json.loads((OUT/'inventory.json').read_text());titles={r['id']:Path(r['download']).name for r in rows}
def panel(key,title):
 p=Image.new('RGBA',(560,332),BG)
 for n,view in enumerate(('A','B')):
  im=Image.open(FRAMES/f'{key}_{view}.png').convert('RGBA');assert im.size==(560,560)
  assert im.getchannel('A').getbbox(),(key,view)
  p.alpha_composite(im.resize((280,280),Image.Resampling.LANCZOS),(n*280,0))
 d=ImageDraw.Draw(p);d.text((8,282),f'{key} — {title}',font=FONT,fill='white');d.text((8,308),'Source gear • independently scaled for comparison',font=SMALL,fill=(186,190,195))
 return p.convert('RGB')
def sheet(keys,name):
 s=Image.new('RGB',(1120,332*((len(keys)+1)//2)),BG[:3])
 for i,(key,title) in enumerate(keys):s.paste(panel(key,title),((i%2)*560,(i//2)*332))
 s.save(OUT/name,quality=94)
sheet([(f'H{i}',titles[f'H{i}']) for i in range(1,8)],'helmets_comparison.jpg')
sheet([('S1_1','Heater shield / outside brief'),('S1_2','Round shield / reinforced face'),('S2','Round shield / central boss'),('H6','Mace, helmet, kite shield pack')],'shields_comparison.jpg')
sheet([('H4','Masked pointed helmet'),('S2','Round central-boss shield'),('H5','Plain nasal helmet alternative'),('H3','Pointed mail helmet alternative')],'shortlist.jpg')
for key in ('H3','H4','H5','S1_2','S2'):
 for view in ('A','B'):
  shutil.copy2(FRAMES/f'{key}_{view}.png',OUT/f'{key}_{view}.png')
print('Comparison sheets and full-resolution shortlist images written.')
