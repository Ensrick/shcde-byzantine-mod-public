"""Publish a compact original-geometry comparison, never overwrite earlier reviews."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--downloads', type=Path, required=True)
    p.add_argument('--font', type=Path, required=True)
    p.add_argument('--name', default='Crusader_Downloaded_Shield_Options_R1_Review.png')
    args = p.parse_args()
    font = ImageFont.truetype(str(args.font), 18)
    small = ImageFont.truetype(str(args.font), 15)
    title = ImageFont.truetype(str(args.font), 25)
    page = Image.new('RGB', (1100, 1330), (235, 238, 240))
    draw = ImageDraw.Draw(page)
    draw.text((24, 17), 'Downloaded Shields: Fronts And Real Rear Grips', font=title, fill=(25, 30, 35))
    draw.text((24, 54), 'Original shapes, matched display height. Not final unit size or Crusader repaint.', font=small, fill=(55, 65, 73))
    columns = ['Front', 'Rear / handles', 'Profile', 'Three-quarter']
    views = ['front', 'back', 'side', 'oblique']
    rows = [('H', 'A. Downloaded heater', 'Medieval+shields; red wooden source finish. Source license unresolved: local evaluation only.'),
            ('K', 'B. Rounded kite', 'mypPi; original leather, curved board, pad and crossed enarmes. CC BY 4.0.'),
            ('T', 'C. Angular kite', 'sheffrator; original board and straps. Neutral AO proof: source has no color map. CC BY 4.0.')]
    for row, (key, label, detail) in enumerate(rows):
        y = 94 + row * 397
        draw.text((24, y), label, font=font, fill=(25, 30, 35))
        draw.text((24, y + 25), detail, font=small, fill=(55, 65, 73))
        for col, (view, heading) in enumerate(zip(views, columns)):
            x = 15 + col * 272
            im = Image.open(args.root / f'{key}_{view}.png').convert('RGBA')
            assert im.getchannel('A').getbbox(), f'Blank shield: {key}/{view}'
            im.thumbnail((260, 320), Image.Resampling.LANCZOS)
            tile = Image.new('RGBA', (260, 320), (214, 220, 224, 255))
            tile.alpha_composite(im, ((260 - im.width) // 2, 0))
            page.paste(tile.convert('RGB'), (x, y + 49))
            draw.text((x + 8, y + 369), heading, font=small, fill=(30, 40, 45))
    file = args.downloads / args.name
    assert not file.exists(), 'Keep earlier author reviews intact'
    page.save(file)
    records = json.loads((args.root / 'render.json').read_text())
    receipt = dict(file=file.name, sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                   dimensions=list(page.size), records=records,
                   author_choice='PENDING; no shield replaced or fitted')
    (args.root / 'published.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(file.name, receipt['sha256'])


if __name__ == '__main__':
    main()
