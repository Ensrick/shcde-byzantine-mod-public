from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'intake.json').read_text())['output']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();outputs=[]
for phase in [0,8,24]:
 out=Image.new('RGB',(1280,2010),'#f0ece4');d=ImageDraw.Draw(out)
 for j,v in enumerate(['right','front','back']):
  for k,tag in enumerate(['before','after']):
   p=O/'proof'/f'{tag}_{v}_{phase:02d}.png';im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,'#f0ece4');bg.alpha_composite(im);out.paste(bg.convert('RGB'),(k*640,j*670+30));d.text((k*640+10,j*670+8),f'{tag} | {v} phase{phase}',fill='#262522')
 p=H/f'proof_before_after_{phase:02d}.jpg';out.save(p,quality=94);outputs.append(dict(file=str(p),sha256=sha(p)))
(H/'proof_media_receipt.json').write_text(json.dumps(dict(outputs=outputs,source_png_sha256={str(p):sha(p) for p in (O/'proof').glob('*.png')},scope='Actual fixed-camera native renders. Cropped equipment proof, not full lance framing. Original native scene/protected motion unchanged.'),indent=2))
