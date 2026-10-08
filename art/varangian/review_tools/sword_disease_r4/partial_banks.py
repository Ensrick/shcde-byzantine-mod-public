"""Build complete native frame-bank chunks while other views render."""
from pathlib import Path
from PIL import Image, ImageDraw
R = Path(__file__).absolute().parents[4]
O = R / 'art/varangian/review/sword_disease_r4'
for folder in (O / 'frames').iterdir():
    files = sorted(folder.glob('*.png'))
    if folder.name not in ('quarter', 'side', 'game'):
        continue
    ready = len(files) // 25 + (1 if len(files) == 163 else 0)
    for bank in range(ready):
        target = O / f'{folder.name}_phases_{bank + 1:02}.jpg'
        if target.exists():
            continue
        chunk = files[bank * 25:min(bank * 25 + 25, 163)]
        sheet = Image.new('RGB', (2000, 400 * ((len(chunk) + 4) // 5)), (42, 45, 48))
        for j, p in enumerate(chunk):
            with Image.open(p) as native:
                assert native.size == (400, 400) and native.mode == 'RGBA'
                bg = Image.new('RGBA', native.size, (42, 45, 48, 255))
                bg.alpha_composite(native)
                frame = bg.convert('RGB')
                ImageDraw.Draw(frame).text((8, 8), f'{folder.name}  {int(p.stem)}', fill='white')
                sheet.paste(frame, (j % 5 * 400, j // 5 * 400))
        sheet.save(target, quality=90)
        print(target.name, flush=True)
