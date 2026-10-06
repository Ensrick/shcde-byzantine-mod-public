"""R55 GIFs (20 fps, the 1.8 s loop) and labelled timelines from a frames folder: py -3 compose.py <subfolder> <suffix>."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/mace_uppercut_r56'); sub, suffix = sys.argv[1], sys.argv[2]
out = W / 'review'; out.mkdir(exist_ok=True); HITS = (28, 64)
for view in sorted(p.name for p in (W / sub).iterdir() if p.is_dir()):
    paths = sorted((W / sub / view).glob('p*.png')); assert len(paths) == 36, (view, len(paths))
    frames = []; sheet = Image.new('RGB', (2048, 280 * 5), (43, 45, 48)); draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(paths):
        f = int(path.stem[1:]); im = Image.open(path).convert('RGBA'); bg = Image.new('RGBA', im.size, (43, 45, 48, 255)); bg.alpha_composite(im)
        frame = bg.convert('RGB').resize((480, 480), Image.Resampling.LANCZOS); d = ImageDraw.Draw(frame)
        d.text((10, 8), f'{f/40:.2f}s', fill='white')
        if f in HITS: d.text((10, 24), 'HIT', fill=(255, 210, 80))
        frames.append(frame)
        x = (i % 8) * 256; y = (i // 8) * 280; sheet.paste(bg.convert('RGB').resize((256, 256), Image.Resampling.LANCZOS), (x, y + 20))
        draw.text((x + 8, y + 4), f'{f:02d} / {f/40:.2f}s' + ('  HIT' if f in HITS else ''), fill=(255, 210, 80) if f in HITS else 'white')
    frames[0].save(out / f'{view}_{suffix}.gif', save_all=True, append_images=frames[1:], duration=50, loop=0, optimize=False)
    sheet.save(out / f'timeline_{view}_{suffix}.jpg', quality=92)
print('composed', sub, suffix)
