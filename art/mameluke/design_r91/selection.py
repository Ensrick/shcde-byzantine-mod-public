"""Source diagnostic overlay only; never texture/sprite editing."""
from pathlib import Path
import json,hashlib,numpy as np
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
A=json.loads((H/'anatomy.json').read_text())['scale'];P=json.loads((H.parent/'design_r90/probe.json').read_text())
R=json.loads((H.parent/'design_r89/render_receipt.json').read_text())
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
canvas=Image.new('RGB',(1280,720),(235,231,220));rows=[]
for col,(name,side,start) in enumerate([('neck_left','r',140),('neck_right','l',137)]):
 row=next(x for x in R['rows'] if x['name']==name)
 assert hashlib.sha256(Path(row['file']).read_bytes()).hexdigest()==row['sha256']
 im=Image.open(row['file']).convert('RGBA').resize((640,640),Image.Resampling.LANCZOS)
 tile=Image.new('RGB',(640,720),(235,231,220));tile.paste(im,(0,80),im);draw=ImageDraw.Draw(tile)
 d=np.array(row['direction']);d/=np.linalg.norm(d);right=np.cross(d,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,d);target=np.array(row['target'])
 def project(p):
  p=np.array(p)-target;return (320+float(p@right)*640/.96,400-float(p@up)*640/.96)
 ids=sorted(i for c in P['components'][start:start+3] for i in c['ids']);assert len(ids)==280
 world=np.array(A['objects']['Mameluke_R88_Cataphract_R83_Full_Original_Torso']['world_mesh']);assert len(world)==5994
 for i in ids:
  x,y=project(world[i]);draw.ellipse((x-1,y-1,x+1,y+1),fill=(0,128,190))
 x,y=project(A['bones']['Head']['world_head']);draw.line((x-8,y,x+8,y),fill=(180,30,30),width=2);draw.line((x,y-8,x,y+8),fill=(180,30,30),width=2)
 draw.text((10,8),name.replace('neck_','').title()+' source: 280 shoulder-cap vertices',font=font,fill=(0,90,140))
 draw.text((10,34),'Red cross: unchanged Head joint; blue: original cap selection',font=font,fill=(35,35,35))
 canvas.paste(tile,(col*640,0));rows.append(dict(view=name,selected_original_cap_vertices=280,source_frame_sha256=row['sha256']))
p=H/'source_anatomy_selection.jpg';assert not p.exists();canvas.save(p,quality=95)
(H/'selection_receipt.json').write_text(json.dumps(dict(file=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),rows=rows,method='Projected actual frame-1 evaluated source vertices and bone anchor onto existing native R89 views. Diagnostic annotation only; hidden-side points included; no source/sprite/texture editing.'),indent=2))
