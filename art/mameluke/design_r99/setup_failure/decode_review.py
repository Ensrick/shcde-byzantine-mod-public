"""Expose every actual GIF frame for visual inspection, not just its poster."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
media=json.loads((H/'media_receipt.json').read_text())
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',12)
for row in media['clips']:
 with Image.open(row['gif']) as clip:
  sheets=[];elapsed=0
  for i in range(clip.n_frames):
   clip.seek(i);frame=clip.convert('RGB');frame.thumbnail((420,226),Image.Resampling.LANCZOS)
   if i%24==0:
    sheet=Image.new('RGB',(4*420,((min(24,clip.n_frames-i)+3)//4)*252),(35,38,44));draw=ImageDraw.Draw(sheet);sheets.append(sheet)
   x=(i%4)*420;y=((i%24)//4)*252;sheet.paste(frame,(x,y))
   draw.text((x+6,y+232),str(i)+' / '+str(elapsed)+' ms',font=font,fill=(220,223,230));elapsed+=clip.info['duration']
  assert elapsed==row['review_duration_ms']
  for i,sheet in enumerate(sheets):
   dest=H/'_work'/(row['kind']+'_decoded_frames_'+str(i+1)+'.jpg');sheet.save(dest,quality=95);print(dest)
