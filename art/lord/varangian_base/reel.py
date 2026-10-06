"""One review reel of several actions (Claude, 2026-10-06).

System Python with Pillow: py -3 reel.py <out.gif> <fps> <dir>=<caption> [<dir>=<caption> ...]
Each <dir> holds <view>_<frame>.png from render_review.py (one view). The actions play one after
another with their caption on top, with one palette for the whole reel and no dithering so the
gold does not shimmer between frames. Also writes <out>_sheet.jpg: three frames per action.
"""
import re, sys
from pathlib import Path
from PIL import Image, ImageDraw
out, fps = Path(sys.argv[1]), float(sys.argv[2])
clips = [a.split('=', 1) for a in sys.argv[3:]]
frames, sheet_rows = [], []
for d, caption in clips:
    files = sorted(Path(d).glob('*_[0-9][0-9][0-9].png'), key=lambda p: int(re.search(r'_(\d{3})\.png', p.name).group(1)))
    nums = [int(re.search(r'_(\d{3})\.png', p.name).group(1)) for p in files]
    step = (nums[1] - nums[0]) if len(nums) > 1 else 1
    clip = []
    for p in files:
        im = Image.open(p).convert('RGB'); dr = ImageDraw.Draw(im)
        dr.rectangle((0, 0, im.width, 18), fill=(20, 20, 24)); dr.text((6, 3), caption, fill=(240, 240, 240))
        clip.append(im)
    frames += [(im, round(1000 * step / fps)) for im in clip]
    sheet_rows.append([clip[0], clip[len(clip) // 2], clip[-1]])
W, H = frames[0][0].size
mosaic = Image.new('RGB', (W, H * 12))
for k, (im, _) in enumerate(frames[::max(1, len(frames) // 12)][:12]): mosaic.paste(im, (0, k * H))
pal = mosaic.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im, _ in frames]
q[0].save(out, save_all=True, append_images=q[1:], duration=[d for _, d in frames], loop=0, optimize=False, disposal=1)
sheet = Image.new('RGB', (W * 3, H * len(sheet_rows)))
for r, row in enumerate(sheet_rows):
    for c, im in enumerate(row): sheet.paste(im, (c * W, r * H))
sheet.save(out.with_name(out.stem + '_sheet.jpg'), quality=88)
print('reel', len(frames), 'frames ->', out)
