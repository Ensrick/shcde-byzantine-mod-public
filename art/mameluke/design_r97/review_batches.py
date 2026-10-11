"""Native-resolution labelled batches for self-inspection, not an independent review."""
from pathlib import Path
import json,hashlib
from PIL import Image
H=Path(__file__).resolve().parent
S=json.loads((H/'scene_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text())
root=Path(S['scene']).parent;out=root/'self_review_batches';out.mkdir(exist_ok=False)
rows=[r for r in M['outputs'] if r['path'].endswith('_before_after.jpg') or r['path'].endswith('_density.jpg')]
pages=[]
for i in range(0,len(rows),2):
    batch=rows[i:i+2];ims=[Image.open(r['path']).convert('RGB') for r in batch]
    page=Image.new('RGB',(max(im.width for im in ims),sum(im.height for im in ims)),(75,78,82));y=0
    for im in ims:page.paste(im,(0,y));y+=im.height
    p=out/('batch_'+str(i//2)+'.jpg');page.save(p,quality=96)
    with p.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    pages.append(dict(path=str(p),sha256=digest,sheets=[r['path'] for r in batch],pixels=list(page.size)))
(H/'self_review_batches.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],pages=pages),indent=2))
print('Created',len(pages),'native-size self-review batches.')
