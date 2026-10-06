"""Package rebuilt-Lord review frames into GIFs and a contact sheet (Claude, 2026-10-05).

System Python with Pillow: py -3 package_review.py <frames_dir> <label> [fps_source=30] [step=2]
Expects <view>_<frame>.png from render_review.py. GIF delays cycle 70/70/60 ms when
step=2 at 30 fps, so playback matches the true speed (15 fps).
"""
import re, sys
from pathlib import Path
from PIL import Image, ImageDraw
D = Path(sys.argv[1]); label = sys.argv[2]
files = sorted(D.glob('*_[0-9][0-9][0-9].png'))
views = []
for f in files:
    v = re.match(r'(.+)_(\d{3})\.png', f.name).group(1)
    if v not in views: views.append(v)
frames = sorted({int(re.match(r'.+_(\d{3})\.png', f.name).group(1)) for f in files})
def im(v, f):
    i = Image.open(D / f'{v}_{f:03d}.png').convert('RGB'); d = ImageDraw.Draw(i)
    d.rectangle((0, 0, i.width, 16), fill=(20, 20, 24)); d.text((4, 2), f'{label}  {v}  frame {f}', fill=(235, 235, 235)); return i
delays = [[70, 70, 60][k % 3] for k in range(len(frames))]
# One palette for the whole clip, no dithering: Pillow otherwise picks a new palette and dither
# pattern per frame, which made the gold armour shimmer from frame to frame (author 2026-10-06:
# "the model and armor are flickering again").
def gif(path, ims):
    step = max(1, len(ims) // 12); W, H = ims[0].size
    mosaic = Image.new('RGB', (W, H * len(ims[::step])))
    for k, x in enumerate(ims[::step]): mosaic.paste(x, (0, k * H))
    pal = mosaic.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q = [x.quantize(palette=pal, dither=Image.Dither.NONE) for x in ims]
    q[0].save(path, save_all=True, append_images=q[1:], duration=delays, loop=0, optimize=False, disposal=1)
row = []
for f in frames:
    ims = [im(v, f) for v in views]; W, H = ims[0].size; c = Image.new('RGB', (W * len(ims), H))
    for k, x in enumerate(ims): c.paste(x, (k * W, 0))
    row.append(c.resize((c.width * 2 // 3, c.height * 2 // 3), Image.LANCZOS))
gif(D / f'{label}_views.gif', row)
for v in views:
    gif(D / f'{label}_{v}.gif', [im(v, f) for f in frames])
sel = frames[::max(1, len(frames) // 10)][:10]; W, H = row[0].size
sheet = Image.new('RGB', (W, H * len(sel)))
for k, f in enumerate(sel): sheet.paste(row[frames.index(f)], (0, k * H))
sheet.save(D / f'{label}_sheet.jpg', quality=88)
print('packaged', len(frames), 'frames,', len(views), 'views ->', D)
