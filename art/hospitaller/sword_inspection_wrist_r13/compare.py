"""Matched native-camera production-material blade-face proof, without garments."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    assert not a.out.exists()
    palette = Path(__file__).resolve().parents[2]/'sentinel/review/team_palette_r64/native_palette.json'
    rgb = np.array(json.loads(palette.read_text())['colours'][1]['rgb'])
    image = Image.new('RGB', (1260, 1076), (243, 246, 247))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 18)
    for row, (folder, index, label) in enumerate(((a.baseline, 0, 'R12 | unchanged resting wrist'),
                                                 (a.candidate, 1, 'R13 | inward inspection turn'))):
        for column, view in enumerate(('front', 'right', 'quarter')):
            neutral = np.array(Image.open(folder/f'neutral_bare_{view}_{index:03d}.png').convert('RGBA'))
            mask = np.array(Image.open(folder/f'mask_bare_{view}_{index:03d}.png').convert('RGBA'))
            assert np.array_equal(neutral[:, :, 3], mask[:, :, 3])
            assert neutral.shape == (504, 420, 4)
            amount = mask[:, :, :1]/255
            neutral[:, :, :3] = np.rint(neutral[:, :, :3]*(1-amount+amount*rgb)).clip(0, 255).astype('uint8')
            tile = Image.new('RGBA', (420, 504), (216, 224, 227, 255))
            tile.alpha_composite(Image.fromarray(neutral))
            x, y = column*420, row*538
            draw.text((x+10, y+10), label+' / '+view, fill='#24343b', font=font)
            image.paste(tile.convert('RGB'), (x, y+34))
    image.save(a.out)
    print(a.out)


if __name__ == '__main__':
    main()
