"""Compact front/back catalogue of the other shield sources."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--jobs', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--font', type=Path, required=True)
    args = parser.parse_args()
    assert not args.out.exists()
    items = json.loads(args.jobs.read_text())
    columns, tile_width, tile_height = 4, 350, 328
    canvas = Image.new('RGB', (columns * tile_width + 60, math.ceil(len(items) / columns) * tile_height + 130), '#e7eaed')
    draw = ImageDraw.Draw(canvas)
    font = lambda size: ImageFont.truetype(str(args.font), size)
    draw.text((25, 17), 'The Other Downloaded Shield Models', font=font(28), fill='#17202b')
    draw.text((25, 54), 'Front and back | Duplicate formats omitted | Full four-angle source renders retained', font=font(18), fill='#35414d')
    checks = []
    for index, item in enumerate(items):
        x = 25 + (index % columns) * tile_width
        y = 95 + (index // columns) * tile_height
        draw.text((x, y), item['label'], font=font(20), fill='#17202b')
        draw.text((x, y + 27), item['source_label'], font=font(14), fill='#35414d')
        for column, view in enumerate(('front', 'back')):
            path = Path(item['directory']) / f"{item['id']}_{view}.png"
            image = Image.open(path).convert('RGBA')
            bounds = image.getchannel('A').getbbox()
            assert bounds and bounds[0] > 0 and bounds[1] > 0 and bounds[2] < image.width and bounds[3] < image.height, (path, bounds)
            panel = Image.new('RGBA', image.size, '#cbd0d5')
            panel.alpha_composite(image)
            panel.thumbnail((166, 210), Image.Resampling.LANCZOS)
            canvas.paste(panel.convert('RGB'), (x + column * 174, y + 53))
            draw.text((x + column * 174, y + 268), view.title(), font=font(14), fill='#35414d')
            checks.append(dict(file=path.name, sha256=hashlib.file_digest(path.open('rb'), 'sha256').hexdigest(),
                               nonblank_alpha_bounds=list(bounds), clipped=False))
        draw.text((x, y + 291), item.get('note', 'Supplied original finish'), font=font(14), fill='#35414d')
    canvas.save(args.out)
    receipt = dict(file=args.out.name, sha256=hashlib.file_digest(args.out.open('rb'), 'sha256').hexdigest(),
                   size=list(canvas.size), sources=checks)
    args.out.with_suffix('.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({k: v for k, v in receipt.items() if k != 'sources'}))


if __name__ == '__main__':
    main()
