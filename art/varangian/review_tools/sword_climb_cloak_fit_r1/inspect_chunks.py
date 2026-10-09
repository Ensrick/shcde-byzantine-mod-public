"""Immutable native review banks as each serial-render chunk finishes."""
import json
from PIL import Image,ImageDraw
from common import *
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
target=OUT/'inspection_banks';target.mkdir(exist_ok=True)
receipts=[]
for view in ('game','quarter','side'):
    folder=OUT/'frames'/view
    if not folder.exists():continue
    files=sorted(folder.glob('*.png'))
    for start in range(0,145,25):
        count=min(25,145-start)
        selected=[folder/f'{f:03}.png' for f in range(start,start+count)]
        if not all(p.exists() for p in selected):continue
        p=target/f'{view}_{start:03}_{start+count-1:03}.jpg'
        if not p.exists():
            sheet=Image.new('RGB',(2000,400*((count+4)//5)),(42,45,48))
            for i,f in enumerate(selected):
                im=Image.open(f).convert('RGBA');assert im.size==(400,400)
                bg=Image.new('RGBA',im.size,(42,45,48,255));bg.alpha_composite(im);bg=bg.convert('RGB')
                ImageDraw.Draw(bg).text((8,8),f'{view} {f.stem}',fill='white');sheet.paste(bg,((i%5)*400,(i//5)*400))
            sheet.save(p,quality=95)
        receipts.append(dict(candidate_sha256=r['candidate_sha256'],view=view,frames=[start,start+count-1],bank_file=str(p),bank_sha256=sha(p),native_pngs={f.name:sha(f) for f in selected}))
record('inspection_banks.json',dict(candidate_sha256=r['candidate_sha256'],banks=receipts,limits='Native ordered image banks. Availability is not evidence of visual inspection.'))
print('BANKS_READY',[(x['view'],x['frames']) for x in receipts])
