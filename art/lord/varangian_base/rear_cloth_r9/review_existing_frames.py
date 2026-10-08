"""Review layout for existing exact native renders; never modify an art asset."""
from pathlib import Path
import sys
import json
from PIL import Image, ImageDraw

src = Path(sys.argv[-2])
out = Path(sys.argv[-1])
assert not out.exists()
out.mkdir(parents=True)
views = ['front', 'quarter', 'left', 'right', 'rear']
phases = [120, 140, 160, 170, 180, 190, 210, 240, 270, 300]
for start in (0, 5):
    selected = phases[start:start + 5]
    page = Image.new('RGB', (360 * len(selected), 508 * len(views)), (39, 41, 42))
    draw = ImageDraw.Draw(page)
    for row, view in enumerate(views):
        for col, frame in enumerate(selected):
            image = Image.open(src / f'{view}_{frame:03d}.png').convert('RGB')
            assert image.size == (360, 480)
            x, y = col * 360, row * 508
            page.paste(image, (x, y + 28))
            draw.text((x + 8, y + 7), f'{view} | native {frame}', fill=(230, 230, 230))
    page.save(out / f'phase_page_{start // 5 + 1}.png')
(out / 'coverage.json').write_text(json.dumps(dict(source=str(src), views=views,
    phases=phases, scope='Existing rendered images laid out for visual review. No new motion or asset edits.'), indent=2))
print('Review pages:', out)
