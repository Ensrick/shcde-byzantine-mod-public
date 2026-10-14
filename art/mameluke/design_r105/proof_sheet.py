from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=json.loads((H/'proofs_render_receipt.json').read_text(encoding='utf-8'));O=Path(R['images'][0]['path']).parent;bg=(35,38,44)
out=O.parent/'proofs_sheet.jpg';sheet=Image.new('RGB',(4*340,3*374),bg);draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
for i,row in enumerate(R['images']):
 p=Path(row['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'];im=Image.open(p).convert('RGBA');base=Image.new('RGB',im.size,bg);base.paste(im,mask=im.getchannel('A'));box=im.getchannel('A').getbbox();assert box
 if row['view']!='wrist':assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=4
 x=(i%4)*340;y=(i//4)*374;sheet.paste(base.resize((340,340),Image.Resampling.LANCZOS),(x,y+34));draw.text((x+8,y+7),row['view']+' · frame '+str(row['frame']),font=font,fill='#ddd');base.save(O/(p.stem+'_dark.jpg'),quality=96)
sheet.save(out,quality=96);print(out)
