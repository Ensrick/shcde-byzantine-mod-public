"""Lay out matched native Cycles views; no repaint or image generation."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

scratch, baseline, out, font = map(Path, sys.argv[1:5])
out.mkdir(parents=True, exist_ok=True)
heading_font = ImageFont.truetype(str(font), 30)
label_font = ImageFont.truetype(str(font), 24)

def sheet(filename, heading, rows, width=700, height=700):
    cols = len(rows[0][1])
    canvas = Image.new('RGBA', (width * cols, 100 + (height + 44) * len(rows)), (48, 52, 55, 255))
    draw = ImageDraw.Draw(canvas)
    draw.text((22, 17), heading, font=heading_font, fill='white')
    draw.text((22, 57), 'Static print review | cloth shape and colors unchanged', font=label_font, fill=(202, 209, 212))
    for row, (rowname, cells) in enumerate(rows):
        assert len(cells) == cols
        for col, (folder, view, label) in enumerate(cells):
            image = Image.open(folder / (view + '.png')).convert('RGBA')
            image.thumbnail((width, height), Image.Resampling.LANCZOS)
            y = 100 + row * (height + 44)
            canvas.alpha_composite(image, (col * width + (width - image.width) // 2, y + (height - image.height) // 2))
            draw.text((col * width + 18, y + height + 7), rowname + ' | ' + label, font=label_font, fill='white')
    path = out / filename
    assert not path.exists(), 'Review outputs must be new; preserve previous sheets'
    canvas.convert('RGB').save(path)
    print(path, flush=True)

styles = [('Templar', 'templar'), ('Jerusalem', 'jerusalem')]
sheet('Mounted_Crusader_Barding_R10_Barding.png', 'Equal larger front and rear crosses',
      [(name, [(scratch / (style + '-c') / 'render', 'print_side', 'True side'),
               (scratch / (style + '-c') / 'render', 'rear_quarter', 'Rear quarter')]) for name, style in styles])
sheet('Mounted_Crusader_Barding_R10_Comparison.png', 'R9 above | R10 equal larger prints below',
      [('R9', [(baseline / (style + '-b') / 'render', 'print_side', name) for name, style in styles]),
       ('R10', [(scratch / (style + '-c') / 'render', 'print_side', name) for name, style in styles])])
sheet('Mounted_Crusader_Barding_R10_Turnaround.png', 'R10 front, opposite side and back',
      [(name, [(scratch / (style + '-c') / 'render', view, label) for view, label in
               [('construction_front', 'Front'), ('construction_right', 'Opposite side'), ('construction_rear', 'Rear')]])
       for name, style in styles], 600, 600)
sheet('Mounted_Crusader_Barding_R10_Mounted.png', 'R10 mounted appearance',
      [(name, [(scratch / (style + '-c') / 'render', 'mounted_quarter', 'Quarter'),
               (scratch / (style + '-c') / 'render', 'mounted_opposite', 'Opposite quarter')]) for name, style in styles])
