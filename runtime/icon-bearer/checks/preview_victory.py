"""Extract contact sheet from the packed private bank, no source art editing."""
import csv
import json
from pathlib import Path
from PIL import Image, ImageDraw

root=Path(__file__).resolve().parents[3]
atlas=root/'runtime/preview/out/identity_units/IconBearerVictory/body_bedouin_healer'
manifest=json.loads((atlas/'manifest.json').read_text())
pages=[Image.open(atlas/p['name']).convert('RGBA') for p in manifest['pages']]
rows={int(r['slot']):r for r in csv.DictReader((atlas/'frames.tsv').open(),delimiter='\t')}
sheet=Image.new('RGB',(8*200,5*245),(69,66,59));d=ImageDraw.Draw(sheet)
for i,phase in enumerate((0,16,48,90,135)):
 for facing in range(8):
  r=rows[phase*8+facing];page=pages[int(r['page'])]
  x,y,w,h=[int(r[k]) for k in ('x','y','w','h')]
  crop=page.crop((x,page.height-y-h,x+w,page.height-y))
  # Two screen pixels per source pixel for inspection; .95 geometry stays runtime-only.
  size=(w*2,h*2);crop=crop.resize(size,Image.Resampling.NEAREST)
  if crop.height>225:crop=crop.resize((round(crop.width*225/crop.height),225),Image.Resampling.NEAREST)
  left=facing*200+(200-crop.width)//2;top=i*245+18
  sheet.paste(crop,(left,top),crop)
  d.text((facing*200+5,i*245+3),f'f{85+phase}, facing {facing}',fill='white')
out=root/'runtime/icon-bearer/out/victory-packed-sheet.jpg';out.parent.mkdir(parents=True,exist_ok=True)
sheet.save(out,quality=95)
print(out)
