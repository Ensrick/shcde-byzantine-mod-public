"""Read complete native groups while rendering; bind provisional banks to hashes.

After packaging, verify identical final bank hashes before crediting inspection.
Never modify native frames or candidate; incomplete current group is skipped.
"""
from pathlib import Path
import json,hashlib,sys
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_adjustment_idles_r2'/sys.argv[-1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((O/'manifest.json').read_text(encoding='utf-8'));assert sha(O/'candidate.blend')==manifest['candidate_sha256'];D=O/'inspection_banks';D.mkdir(exist_ok=True);P=D/'receipt.json';records=json.loads(P.read_text(encoding='utf-8')) if P.exists() else {}
for view in ['game','quarter','side']:
 for part,start in enumerate(range(0,90,12),1):
  key=f'{view}_bank_{part:02d}.jpg'
  if key in records:continue
  files=[O/'frames'/view/f'{f:03d}.png' for f in range(start,min(start+12,90))]
  # Last current frame can be in-flight. Require next PNG, or final view receipt.
  if not all(p.exists() for p in files):continue
  finished=json.loads((O/'render_receipt.json').read_text(encoding='utf-8')) if (O/'render_receipt.json').exists() else {}
  if view not in finished and not (O/'frames'/view/f'{min(start+12,90):03d}.png').exists():continue
  images=[];hashes={}
  for p in files:
   im=Image.open(p).convert('RGBA');im.load();hashes[p.name]=sha(p);bg=Image.new('RGBA',im.size,(42,45,48,255));bg.alpha_composite(im);bg=bg.convert('RGB');ImageDraw.Draw(bg).text((8,8),f'{view}  {p.stem}',fill='white');images.append(bg)
  bank=Image.new('RGB',(1680,480*((len(images)+3)//4)),(42,45,48))
  for i,im in enumerate(images):bank.paste(im,((i%4)*420,(i//4)*480))
  target=D/key;assert not target.exists();bank.save(target,quality=94);records[key]={'candidate_sha256':manifest['candidate_sha256'],'native_frames':hashes,'sha256':sha(target)};print(key,flush=True)
P.write_text(json.dumps(records,indent=2),encoding='utf-8')
