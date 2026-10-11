"""Actual face-bearing lower neck, excluding masked scalp and unused vertices."""
from pathlib import Path
import json,numpy as np,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;A=json.loads((H/'anatomy.json').read_text())['scale'];B=json.loads((H.parent/'design_r90/neck_boundaries.json').read_text())['CC0_Head_Only'];D=json.loads((H/'diagnostic_receipt.json').read_text())
co=np.array(B['coords']);weights=dict(B['groups']);used=A['objects']['CC0_Head_Only']['face_original_ids'];ids=[i for i in used if co[i,2]<1.455 and weights[i].get('Head',0)<.4 and sum(w for n,w in weights[i].items() if n in ['neck_01','spine_03','clavicle_l','clavicle_r'])>.6];assert len(ids)>30
O={i:p for i,p in zip(used,A['objects']['CC0_Head_Only']['face_world_vertices'])};font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17);canvas=Image.new('RGB',(960,530),(235,231,220))
for col,(n,d) in enumerate([('front',(0,1,-.08)),('side',(1,0,-.08))]):
 r=next(x for x in D['rows'] if x['name']==n);assert hashlib.sha256(Path(r['file']).read_bytes()).hexdigest()==r['sha256'];im=Image.open(r['file']).convert('RGBA');tile=Image.new('RGB',(480,530),(235,231,220));tile.paste(im,(0,50),im);draw=ImageDraw.Draw(tile);d=np.array(d,dtype=float);d/=np.linalg.norm(d);right=np.cross(d,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,d)
 for i in ids:
  p=np.array(O[i])-np.array([0,-.315,2.04]);x=240+p@right*480/.54;y=290-p@up*480/.54;draw.ellipse((x-1.5,y-1.5,x+1.5,y+1.5),fill=(0,135,200))
 draw.text((8,8),n.title()+': actual lower neck — '+str(len(ids))+' vertices',fill=(25,25,25),font=font);canvas.paste(tile,(col*480,0))
p=H/'actual_neck_selection.jpg';assert not p.exists();canvas.save(p,quality=95)
(H/'neck_selection.json').write_text(json.dumps(dict(ids=ids,count=len(ids),head_original_geometry=A['objects']['CC0_Head_Only']['geometry'],criterion='Face-bearing evaluated original IDs, bind Z<1.455, Head weight<.4, neck/spine/clavicle weights>.6; original scalp/face/loose legacy vertices excluded.',source_scene=A['scene'],source_sha256=A['sha256'],diagnostic_only=True),indent=2))
