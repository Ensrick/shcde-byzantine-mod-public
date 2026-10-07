"""Preserve and show all matched grip diagnostic phases."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());out=Path(m['raw_render_root'])/'review';font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
for view in ('shield_back','unoccluded'):
 for band,frames in enumerate(((1,49),(58,121)),1):
  panel=Image.new('RGB',(1280,1344),(35,35,35))
  for row,label in enumerate(('baseline','corrected')):
   for col,f in enumerate(frames):
    im=Image.open(Path(m['raw_render_root'])/'grip_review'/label/f'{view}_{f:03d}.png').convert('RGBA');panel.paste(im,(col*640,row*672+32),im.getchannel('A'));ImageDraw.Draw(panel).text((col*640+8,row*672+4),f'{label} / {view} / frame {f}',font=font,fill='white')
  panel.save(out/f'grip_compare_{view}_{band}.jpg',quality=95)
