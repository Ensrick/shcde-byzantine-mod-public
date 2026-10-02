"""Arrange authentic Cycles renders; do not retouch the model or textures."""
import json,hashlib,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
def panel(path,label):
    im=Image.open(path).convert('RGBA')
    bg=Image.new('RGB',(im.width,im.height+30),(48,50,53))
    bg.paste(im,(0,30),im)
    ImageDraw.Draw(bg).text((10,4),label,fill=(235,235,235),font=font)
    return bg
files=[]
partial='--available' in sys.argv
for view in ['three_quarter','side','sprite']:
    paths=[HERE/'frames/inspection'/view/f'{i:03d}.png' for i in range(1,121,3)]
    if partial and not all(p.exists() for p in paths):continue
    assert all(p.exists() for p in paths),view
    ims=[panel(p,'Weapon inspection - '+view.replace('_',' ')) for p in paths]
    dest=HERE/f'inspection_{view}.gif'
    ims[0].save(dest,save_all=True,append_images=ims[1:],duration=[150]*40,
                loop=0,disposal=2,optimize=False)
    with Image.open(dest) as test:
        total=sum((test.seek(i) or test.info.get('duration',0)) for i in range(test.n_frames))
        assert test.n_frames==40 and total==6000,(test.n_frames,total)
    tiles=[panel(p,f'Frame {1+i*3}').resize((210,245)) for i,p in enumerate(paths)]
    sheet=Image.new('RGB',(1680,1225),(48,50,53))
    for i,t in enumerate(tiles):sheet.paste(t,((i%8)*210,(i//8)*245))
    sheet.save(HERE/f'phases_{view}.jpg',quality=92)
    files.append({'name':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),
                  'bytes':dest.stat().st_size,'frames':40,'duration_ms':total})
proofpaths=[HERE/'proof/inspection'/view/'061.png' for view in ['front','side','back','three_quarter']]
assert all(p.exists() for p in proofpaths)
sheet=Image.new('RGB',(1680,490),(48,50,53))
for i,(view,p) in enumerate(zip(['Front','Side','Back','Three quarter'],proofpaths)):
    sheet.paste(panel(p,'Inspection at peak: '+view),(i*420,0))
sheet.save(HERE/'turnaround.png')
assert files
manifest={'status':'Author review pending; no export or installation.',
          'complete':len(files)==3,
          'rendering':'Actual 3D model; Cycles sprite lighting, R22 red team tint, six samples with denoising. Only arranging rendered pixels.',
          'candidate_sha256':json.loads((HERE/'receipt.json').read_text())['candidate_sha256'],
          'files':files}
(HERE/'review_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('INSPECTION REVIEWS COMPOSED',*[p['name'] for p in files])
