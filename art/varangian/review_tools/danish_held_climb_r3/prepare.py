"""Composite native frames for video and prepare chronological inspection sheets."""
import json
from PIL import Image, ImageDraw

from common import *

render = json.loads((WORK / 'render.json').read_text())
inputs = {}
for view, record in render['views'].items():
    assert len(record['frames']) == 145
    output = MEDIA / 'rgb' / view
    output.mkdir(parents=True, exist_ok=False)
    banks = MEDIA / 'banks' / view
    banks.mkdir(parents=True, exist_ok=False)
    inputs[view] = {}
    for start in range(0, 145, 30):
        end = min(start+30,145)
        sheet = Image.new('RGB', (1152, 210*((end-start+5)//6)), (221,225,230))
        labels = ImageDraw.Draw(sheet)
        for index in range(start,end):
            name = f'{index:03d}.png'
            path = MEDIA / 'frames' / view / name
            assert sha(path) == record['frames'][name]
            with Image.open(path) as source:
                rgba = source.convert('RGBA')
            assert rgba.size == (320,320)
            backdrop = Image.new('RGBA', rgba.size, (183,190,196,255))
            backdrop.alpha_composite(rgba)
            rgb = backdrop.convert('RGB')
            rgb.save(output/name)
            inputs[view][name] = sha(output/name)
            column, row = (index-start)%6, (index-start)//6
            sheet.paste(rgb.resize((192,192), Image.Resampling.LANCZOS), (column*192,row*210))
            labels.text((column*192+5,row*210+193), f'{view}  {index:03d}  {index/30:.2f}s', fill=(15,15,15))
        sheet.save(banks/f'{start:03d}-{end-1:03d}.jpg', quality=92, subsampling=0)
write('media_inputs.json', dict(candidate_sha256=render['candidate_sha256'], rgb_inputs=inputs))
