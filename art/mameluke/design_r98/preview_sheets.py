"""Review layout of unmodified native probes, before full motion rendering."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
for kind in ['idle','walk']:
 rows=json.loads((H/(kind+'_probe_v2_render_receipt.json')).read_text())['images']
 out=Image.new('RGB',(1152,1236),(35,38,44));draw=ImageDraw.Draw(out)
 for i,row in enumerate(rows):
  im=Image.open(row['path']).convert('RGBA');im.thumbnail((384,384),Image.Resampling.LANCZOS)
  x=(i//3)*384;y=(i%3)*412;out.paste(im,(x,y),im.getchannel('A'))
  draw.text((x+8,y+389),row['view']+' / frame '+str(row['frame']),font=font,fill=(220,223,230))
 dest=H/'_work'/(kind+'_probe_v2_sheet.jpg');out.save(dest,quality=95);print(dest)
