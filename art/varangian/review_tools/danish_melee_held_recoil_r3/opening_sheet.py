"""Show the held-axe opening at a fixed close scale in both cameras."""
from PIL import Image, ImageDraw

from common import *

samples = (0, 2, 6, 12, 22)
render = read(WORK/'render.json')
assert render['candidate_sha256']==sha(CANDIDATE)
tile_size = (226, 276)
sheet = Image.new('RGB', (tile_size[0]*len(samples), tile_size[1]*2), (40,43,47))
labels = ImageDraw.Draw(sheet)
receipts = {}
for row, view in enumerate(('game','side')):
    with Image.open(MEDIA/'frames'/view/'000.png') as image:
        # Exclude isolated blood pixels below the standing figure.
        crop = image.getchannel('A').crop((0,0,400,285)).getbbox()
    x1, y1, x2, y2 = crop
    crop = (x1-20,y1-15,x2+20,y2+12)
    for column, frame in enumerate(samples):
        path = MEDIA/'frames'/view/f'{frame//2:03d}.png'
        digest = sha(path)
        assert render['views'][view][path.name] == digest
        with Image.open(path) as source:
            body = source.crop(crop).convert('RGBA')
        scale = min(tile_size[0]/body.width, (tile_size[1]-24)/body.height)
        body = body.resize((round(body.width*scale), round(body.height*scale)), Image.Resampling.LANCZOS)
        x = column*tile_size[0]
        y = row*tile_size[1]
        sheet.paste(body,(x+(tile_size[0]-body.width)//2,y),body)
        labels.text((x+8,y+tile_size[1]-20),f'{view} | {frame/30:.2f} s',fill='white')
        receipts[f'{view}/{frame}'] = digest
path = MEDIA/'held_axe_opening.png'
assert not path.exists()
sheet.save(path)
write('opening_sheet.json',dict(candidate_sha256=sha(CANDIDATE),path=str(path),sha256=sha(path),sources=receipts))
