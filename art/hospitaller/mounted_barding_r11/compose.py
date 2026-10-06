"""Apply the existing native pixel tint and arrange original Cycles previews."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def tint(folder):
    receipt = json.loads((folder / 'build_receipt.json').read_text())
    rgb = np.array(receipt['native_rgb'])
    output = folder / 'tinted'
    output.mkdir(exist_ok=False)
    checks = []
    for beauty_path in sorted((folder / 'render').glob('neutral_*.png')):
        name = beauty_path.stem.removeprefix('neutral_')
        mask_path = folder / 'render' / ('mask_' + name + '.png')
        beauty = np.array(Image.open(beauty_path).convert('RGBA'))
        mask = np.array(Image.open(mask_path).convert('RGBA'))
        assert beauty.shape == mask.shape
        coverage = mask[:, :, 0:1].astype(float) / 255
        result = beauty.copy()
        result[:, :, :3] = np.rint(beauty[:, :, :3] * (1 + coverage * (rgb - 1))).astype(np.uint8)
        assert np.array_equal(result[:, :, 3], beauty[:, :, 3])
        assert np.array_equal(result[:, :, :3][coverage[:, :, 0] == 0], beauty[:, :, :3][coverage[:, :, 0] == 0])
        path = output / (name + '.png')
        Image.fromarray(result).save(path)
        checks.append({'view': name, 'alpha_exact': True, 'zero_mask_rgb_exact': True,
                       'team_pixels': int(((coverage[:, :, 0] > 0) & (beauty[:, :, 3] > 0)).sum()),
                       'neutral_sha256': sha(beauty_path), 'mask_sha256': sha(mask_path), 'tinted_sha256': sha(path)})
    assert len(checks) == 9 and all(c['team_pixels'] > 0 for c in checks)
    (folder / 'tint_checks.json').write_text(json.dumps({'native_rgb': receipt['native_rgb'],
        'pixel_shader': 'sourceRGB*(1-maskR+maskR*rendererTeamRGB)', 'checks': checks}, indent=2))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('scratch', type=Path)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('font', type=Path)
    args = parser.parse_args()
    for team in ('black', 'red'):
        tint(args.scratch / (team + '-a'))
    heading_font = ImageFont.truetype(str(args.font), 30)
    label_font = ImageFont.truetype(str(args.font), 24)
    args.output.mkdir(parents=True, exist_ok=True)

    def sheet(filename, heading, rows, width=700, height=700):
        cols = len(rows[0][1])
        canvas = Image.new('RGBA', (width * cols, 100 + (height + 44) * len(rows)), (48, 52, 55, 255))
        draw = ImageDraw.Draw(canvas)
        draw.text((22, 17), heading, font=heading_font, fill='white')
        draw.text((22, 57), 'Current barding | white crosses, deep cloth | static review', font=label_font, fill=(202, 209, 212))
        for row, (label, cells) in enumerate(rows):
            for col, (folder, view, caption) in enumerate(cells):
                image = Image.open(folder / (view + '.png')).convert('RGBA')
                image.thumbnail((width, height), Image.Resampling.LANCZOS)
                y = 100 + row * (height + 44)
                canvas.alpha_composite(image, (col * width + (width - image.width) // 2, y + (height - image.height) // 2))
                draw.text((col * width + 18, y + height + 7), label + ' | ' + caption, font=label_font, fill='white')
        path = args.output / filename
        assert not path.exists()
        canvas.convert('RGB').save(path)
        print(path, flush=True)

    teams = [('Hospitaller black', 'black'), ('Hospitaller red', 'red')]
    sheet('Mounted_Hospitaller_R11_Palette.png', 'Hospitaller restored on the current barding',
          [(name, [(args.scratch / (team + '-a') / 'tinted', 'construction_left', 'Side'),
                   (args.scratch / (team + '-a') / 'tinted', 'mounted_close', 'Outfit detail')]) for name, team in teams])
    sheet('Mounted_Hospitaller_R11_Turnaround.png', 'Hospitaller: front, opposite side and rear quarter',
          [(name, [(args.scratch / (team + '-a') / 'tinted', view, label) for view, label in
                   [('construction_front', 'Front'), ('construction_right', 'Opposite side'), ('rear_quarter', 'Rear quarter')]])
           for name, team in teams], 600, 600)
    sheet('Mounted_Orders_R11_Comparison.png', 'Current barding: Hospitaller, Templar and Jerusalem',
          [('Hospitaller black', [(args.scratch / 'black-a' / 'tinted', 'construction_left', 'Side'),
                                 (args.scratch / 'black-a' / 'tinted', 'mounted_quarter', 'Mounted')]),
           ('Hospitaller red', [(args.scratch / 'red-a' / 'tinted', 'construction_left', 'Side'),
                               (args.scratch / 'red-a' / 'tinted', 'mounted_quarter', 'Mounted')]),
           ('Templar', [(args.baseline / 'templar-c' / 'render', 'construction_left', 'Side'),
                        (args.baseline / 'templar-c' / 'render', 'mounted_quarter', 'Mounted')]),
           ('Jerusalem', [(args.baseline / 'jerusalem-c' / 'render', 'construction_left', 'Side'),
                          (args.baseline / 'jerusalem-c' / 'render', 'mounted_quarter', 'Mounted')])])

if __name__ == '__main__':
    main()
