"""Crop each complete camera to a fixed envelope, then make review frames and banks."""
from PIL import Image,ImageDraw

from common import *

render = read(WORK/'render.json')
result = {}
for view, files in render['views'].items():
    assert len(files)==82
    transparency = []
    for name,digest in files.items():
        path = MEDIA/'frames'/view/name
        assert sha(path)==digest
        with Image.open(path) as image:
            assert image.size==(400,400)
            transparency.append(image.getchannel('A').getbbox())
    assert all(transparency)
    left = max(0,min(b[0] for b in transparency)-18)
    top = max(0,min(b[1] for b in transparency)-18)
    right = min(400,max(b[2] for b in transparency)+18)
    bottom = min(400,max(b[3] for b in transparency)+18)
    crop = (left,top,right,bottom)
    output = MEDIA/'rgb'/view
    output.mkdir(parents=True,exist_ok=False)
    banks = MEDIA/'banks'/view
    banks.mkdir(parents=True,exist_ok=False)
    hashes={}
    for start in range(0,82,20):
        stop=min(start+20,82)
        sheet=Image.new('RGB',(1100,238*((stop-start+4)//5)),(211,215,219))
        label=ImageDraw.Draw(sheet)
        for i in range(start,stop):
            name=f'{i:03d}.png'
            with Image.open(MEDIA/'frames'/view/name) as source:
                pixels=source.crop(crop).convert('RGBA')
            scale=380/max(pixels.size)
            pixels=pixels.resize(tuple(round(n*scale) for n in pixels.size),Image.Resampling.LANCZOS)
            bg=Image.new('RGBA',(400,400),(40,43,47,255))
            bg.alpha_composite(pixels,((400-pixels.width)//2,(400-pixels.height)//2))
            rgb=bg.convert('RGB')
            rgb.save(output/name)
            hashes[name]=sha(output/name)
            x=(i-start)%5*220
            y=(i-start)//5*238
            sheet.paste(rgb.resize((220,220),Image.Resampling.LANCZOS),(x,y))
            label.text((x+5,y+221),f'{i/15:.2f}s | {view}',fill=(10,10,10))
        sheet.save(banks/f'{start:03d}-{stop-1:03d}.jpg',quality=93,subsampling=0)
    result[view]=dict(files=hashes,crop=crop)
write('media_inputs.json',dict(candidate_sha256=render['candidate_sha256'],views=result))
