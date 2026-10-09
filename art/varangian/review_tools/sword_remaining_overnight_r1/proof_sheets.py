"""Label diagnostic stills only after verifying their current candidate receipt."""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
r=json.loads((OUT/'manifest.json').read_text());proof=json.loads((OUT/'cloth_proof_receipt.json').read_text())
assert proof['candidate_sha256']==r['candidate_sha256']==sha(OUT/r['candidate'])
for view in proof['views']:
 canvas=Image.new('RGB',(1200,1200),(42,45,48))
 assert len(proof['frames'])==9
 for i,f in enumerate(proof['frames']):
  name=f'cloth_proof_{view}_{f:03}_{r["candidate_sha256"][:8]}.png';assert name in proof['paths']
  im=Image.open(OUT/name).convert('RGBA');assert im.size==(400,400)
  bg=Image.new('RGBA',im.size,(42,45,48,255));bg.alpha_composite(im)
  canvas.paste(bg.convert('RGB'),(i%3*400,i//3*400));ImageDraw.Draw(canvas).text((i%3*400+8,i//3*400+8),f'{view} {f}',fill='white')
 canvas.save(OUT/f'cloth_proof_{view}_sheet.jpg',quality=92)
