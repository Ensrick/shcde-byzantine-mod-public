"""Inspect finished native phases while other views render; never infer completion."""
from pathlib import Path
import json,hashlib,sys
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r106');view=sys.argv[-1];rows=[r for r in json.loads((H/'loops_progress.json').read_text(encoding='utf-8')) if r['view']==view];assert [r['frame'] for r in rows]==list(range(1,289,3))
for page in range(3):
 file=O/(view+'_native_phase_preflight_'+str(page+1)+'.jpg');assert not file.exists();sheet=Image.new('RGB',(1440,840),(35,38,44));d=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',12)
 for cell,r in enumerate(rows[page*32:(page+1)*32]):
  p=Path(r['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];im=Image.open(p).convert('RGBA');base=Image.new('RGB',im.size,(35,38,44));base.paste(im,mask=im.getchannel('A'));x=cell%8*180;y=cell//8*210;sheet.paste(base.resize((180,180),Image.Resampling.LANCZOS),(x,y+22));d.text((x+4,y+3),f'{r["seconds"]:.3f}s',font=font,fill='#ddd')
 sheet.save(file,quality=96)
print('All96 native phases available for '+view+'; other views not presumed complete.')
