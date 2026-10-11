"""Arrange native-size review sheets for authoring-agent visual inspection."""
from pathlib import Path
import hashlib,json
from PIL import Image
H=Path(__file__).resolve().parent
S=json.loads((H/'scene_receipt_v2.json').read_text());M=json.loads((H/'media_receipt.json').read_text())
root=Path(S['scene']).parent;out=root/'self_review_batches';assert not out.exists();out.mkdir()
sources={Path(r['path']).name:Path(r['path']) for r in M['outputs'] if r['path'].endswith('.jpg')}
sets={
 'reference':[[key+'_upper_actual_reference.jpg' for key in list(S['registry'])[i:i+2]] for i in range(0,10,2)],
 'mounted':[[key+'_mounted_gold_silver.jpg' for key in ['warm','blue_grey','ruddy','brass','charcoal'][i:i+2]] for i in range(0,5,2)],
 'density':[[key+'_native_density.jpg' for key in list(S['registry'])[i:i+2]] for i in range(0,10,2)],
 'opposite':[['front.jpg','side.jpg','back.jpg']],
 'reference_mounted':[['ruddy_gold_mounted_actual_reference.jpg','brass_gold_mounted_actual_reference.jpg']]}
rows=[]
for kind,batches in sets.items():
    for n,names in enumerate(batches):
        images=[Image.open(sources[name]).convert('RGB') for name in names]
        im=Image.new('RGB',(max(x.width for x in images),sum(x.height for x in images)),(75,78,82));y=0
        for x in images:im.paste(x,(0,y));y+=x.height
        dest=out/(kind+'_'+str(n)+'.jpg');im.save(dest,quality=96)
        with dest.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        rows.append(dict(path=str(dest),sha256=digest,sheets=[str(sources[name]) for name in names],pixels=list(im.size)))
(H/'self_review_batches.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],outputs=rows,
    method='Native-size dark sheets arranged vertically, no rescaling/color changes. JPEG is a review convenience, raw PNGs remain authority.'),indent=2))
print('Prepared',len(rows),'native-size visual review batches.')
