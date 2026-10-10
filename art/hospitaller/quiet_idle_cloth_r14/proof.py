"""Matching native-mask five-phase proof for a scoped garment or idle review."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--label',required=True)
    a = p.parse_args()
    r = json.loads((a.raw/'render.json').read_text())
    palette = Path(__file__).resolve().parents[2]/'sentinel/review/team_palette_r64/native_palette.json'
    rgb = np.array(json.loads(palette.read_text())['colours'][1]['rgb'])
    w,h = r['dimensions']
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
    output = Image.new('RGB',(w*5,(h+28)*4+40),(243,246,247))
    draw = ImageDraw.Draw(output)
    draw.text((10,10),a.label,font=font,fill='#24343b')
    indices = [0,len(r['frames'])//4,len(r['frames'])//2,3*len(r['frames'])//4,len(r['frames'])-1]
    for row,(state,view) in enumerate((('clothed','front'),('bare','front'),('clothed','right'),('bare','right'))):
        for column,index in enumerate(indices):
            neutral = np.array(Image.open(a.raw/f'neutral_{state}_{view}_{index:03d}.png').convert('RGBA'))
            mask = np.array(Image.open(a.raw/f'mask_{state}_{view}_{index:03d}.png').convert('RGBA'))
            assert np.array_equal(neutral[:,:,3],mask[:,:,3])
            amount = mask[:,:,:1]/255
            neutral[:,:,:3] = np.rint(neutral[:,:,:3]*(1-amount+amount*rgb)).clip(0,255).astype('uint8')
            panel = Image.new('RGBA',(w,h),(216,224,227,255))
            panel.alpha_composite(Image.fromarray(neutral))
            x,y = column*w,40+row*(h+28)
            draw.text((x+5,y),f'{state} {view} {(r["frames"][index]-r["frames"][0])/30:.1f}s',font=font,fill='#24343b')
            output.paste(panel.convert('RGB'),(x,y+25))
    output.save(a.out)


if __name__ == '__main__':
    main()
