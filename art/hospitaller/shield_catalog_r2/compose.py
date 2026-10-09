"""Publish labeled source-render sheets without modifying the rendered source pixels."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--jobs', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--font', type=Path, required=True)
    args = parser.parse_args()
    assert not args.out.exists()
    specification = json.loads(args.jobs.read_text())
    cell = specification.get('cell_width', 300)
    image_height = round(cell * 540 / 430)
    row_height = image_height + 88
    width = cell * 4 + 80
    height = 112 + row_height * len(specification['items']) + 64
    canvas = Image.new('RGB', (width, height), '#e7eaed')
    draw = ImageDraw.Draw(canvas)
    font = lambda size: ImageFont.truetype(str(args.font), size)
    draw.text((30, 18), specification['title'], font=font(29), fill='#17202b')
    draw.text((30, 57), 'Actual downloaded 3D models | Original geometry and finishes | Not fitted or repainted', font=font(18), fill='#35414d')
    for column, view in enumerate(('Front', 'Back / Grips', 'Profile', 'Oblique')):
        draw.text((40 + column * cell, 86), view, font=font(18), fill='#35414d')
    checks = []
    for row, item in enumerate(specification['items']):
        y = 118 + row_height * row
        draw.text((30, y), item['label'], font=font(23), fill='#17202b')
        draw.text((30, y + 29), item.get('note', ''), font=font(16), fill='#35414d')
        for column, view in enumerate(('front', 'back', 'profile', 'oblique')):
            path = Path(item['directory']) / f"{item['id']}_{view}.png"
            image = Image.open(path).convert('RGBA')
            bounds = image.getchannel('A').getbbox()
            assert bounds and bounds[0] > 0 and bounds[1] > 0 and bounds[2] < image.width and bounds[3] < image.height, (path, bounds)
            panel = Image.new('RGBA', image.size, '#cbd0d5')
            panel.alpha_composite(image)
            panel.thumbnail((cell - 12, image_height - 12), Image.Resampling.LANCZOS)
            canvas.paste(panel.convert('RGB'), (40 + column * cell, y + 58))
            checks.append(dict(file=path.name, sha256=hashlib.file_digest(path.open('rb'), 'sha256').hexdigest(),
                               nonblank_alpha_bounds=list(bounds), clipped=False))
    draw.text((30, height - 43), specification.get('footer', 'Display heights normalized for comparison, not proposed in-game sizes.'), font=font(17), fill='#35414d')
    canvas.save(args.out)
    receipt = dict(file=args.out.name, sha256=hashlib.file_digest(args.out.open('rb'), 'sha256').hexdigest(),
                   size=list(canvas.size), sources=checks)
    args.out.with_suffix('.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({k: v for k, v in receipt.items() if k != 'sources'}))


if __name__ == '__main__':
    main()
