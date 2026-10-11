import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();proof=json.loads((O/'proof_manifest_clean.json').read_bytes());files=[]
for action in ('standing_aim_0','standing_aim_4'):
 sheet=Image.new('RGB',(1500,1370),(155,155,155));draw=ImageDraw.Draw(sheet)
 for i,f in enumerate((691,751)):
  for j,view in enumerate(('right','rear','front_quarter')):
   row=next(r for r in proof['frames'] if r['action']==action and r['frame']==f and r['view']==view);p=O/row['file'];assert sha(p)==row['sha256'];im=Image.open(p).convert('RGBA');sheet.paste(im,(j*500,i*685+35),im);draw.text((j*500+8,i*685+10),view.replace('_',' ').title()+' '+('Rest' if i==0 else 'Draw / turn'),fill=(15,15,15))
 dest=O/(action+'_sling_close_clean.jpg');sheet.save(dest,quality=96);files.append({'file':dest.name,'sha256':sha(dest)})
(O/'proof_layout_clean.json').write_text(json.dumps({'operations':'Native pixels on gray backing with labels only','files':files},indent=2)+'\n')
