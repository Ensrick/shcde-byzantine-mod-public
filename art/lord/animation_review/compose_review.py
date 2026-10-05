"""Arrange genuine baseline render pixels; no generative image edits."""
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent / 'r0_baseline'


def sheet(names, out, size):
    width, height = size
    result = Image.new('RGB', (width * len(names), height + 34), (34, 36, 40))
    draw = ImageDraw.Draw(result)
    for i, (name, label) in enumerate(names):
        im = Image.open(HERE / 'frames' / (name + '.png')).convert('RGBA')
        im.thumbnail((width, height), Image.Resampling.LANCZOS)
        result.paste(im, (i*width + (width-im.width)//2, 34 + (height-im.height)//2), im)
        draw.text((i*width+10, 10), label, fill=(237, 237, 238))
    result.save(HERE / out)


sheet([('front','Current guard: front'), ('threequarter','Three-quarter'),
       ('right_side','Right side'), ('back','Back')], 'guard_overview.png', (280,347))
sheet([('grips_front','Current grips: front'), ('grips_side','Side: lower hand misses haft')],
      'grip_diagnostic.png', (420,520))
print('LORD_BASELINE_SHEETS_OK')
