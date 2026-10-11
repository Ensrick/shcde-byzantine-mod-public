"""Lay out native static proofs; labels/background only, no art edits."""
import hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent
m=json.loads((O/'static_fitting_A.json').read_bytes())
for kind,size in (('close',(500,620)),('full',(400,650))):
 w,h=size;out=Image.new('RGB',(w*2,(h+36)*2),(165,165,165));d=ImageDraw.Draw(out)
 for i,view in enumerate(('right','rear','front_quarter','back_right')):
  row=next(r for r in m['native_renders'] if r['view']==view and r['kind']==kind);p=O/row['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'];im=Image.open(p).convert('RGBA');assert im.size==size;x=i%2*w;y=i//2*(h+36);out.paste(im,(x,y+36),im);d.text((x+8,y+12),view.replace('_',' ')+' | STATIC placement only',fill=(8,8,8))
 out.save(O/('saddle_side_'+kind+'.jpg'),quality=96)
print('Native four-angle close/full sheets composed.')
