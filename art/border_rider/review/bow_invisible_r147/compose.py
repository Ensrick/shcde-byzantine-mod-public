"""Label and arrange native render pixels; do not alter character art."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((O/'render_manifest.json').read_bytes());outputs=[]
for ident in ('standing_aim_0','moving_aim_4'):
    canvas=Image.new('RGB',(1680,800),(139,139,139));d=ImageDraw.Draw(canvas)
    for i,view in enumerate(('front','side','rear')):
        row=next(r for r in m['frames'] if r['action']==ident and r['view']==view)
        path=O/row['file'];assert sha(path)==row['sha256']
        im=Image.open(path).convert('RGBA');back=Image.new('RGBA',im.size,(139,139,139,255));back.alpha_composite(im)
        canvas.paste(back.convert('RGB'),(i*560,40));d.text((i*560+12,10),view.title(),fill=(20,20,20),font_size=24)
    path=O/(ident+'_bow_only.jpg');canvas.save(path,quality=94)
    outputs.append({'file':path.name,'sha256':sha(path)})
(O/'layout_manifest.json').write_text(json.dumps(outputs,indent=2)+'\n',encoding='utf-8',newline='\n')
print('Native bow-only three-angle proofs composed.')
