"""Native RGB review sheets/GIFs, with every rendered phase retained."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

p = argparse.ArgumentParser()
p.add_argument('--raw', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--palette', type=Path, required=True)
p.add_argument('--font', required=True)
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=False)
r = json.loads((a.raw / 'render.json').read_text())
rgb = np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
font = ImageFont.truetype(a.font, 15)
w, h = r['dimensions']
panels, checks = {}, []
for view in r['views']:
    for frame in r['frames']:
        neutral = np.array(Image.open(a.raw / f'neutral_{view}_{frame:03d}.png').convert('RGBA'))
        mask = np.array(Image.open(a.raw / f'mask_{view}_{frame:03d}.png').convert('RGBA'))
        assert np.array_equal(neutral[:, :, 3], mask[:, :, 3])
        coverage = mask[:, :, :1] / 255.
        tinted = neutral.copy()
        tinted[:, :, :3] = np.rint(neutral[:, :, :3] * (1 - coverage + coverage * rgb)).clip(0, 255).astype(np.uint8)
        y, x = np.where(tinted[:, :, 3] > 0)
        assert len(x) > 1500
        margin = int(min(x.min(), y.min(), w - 1 - x.max(), h - 1 - y.max()))
        assert margin >= 8, (view, frame, margin)
        checks.append(dict(view=view, frame=frame, alpha_pixels=len(x), margin=margin))
        canvas = Image.new('RGBA', (w, h), (214, 222, 226, 255))
        canvas.alpha_composite(Image.fromarray(tinted))
        panels[view, frame] = canvas.convert('RGB')

frames = []
for frame in r['frames']:
    canvas = Image.new('RGB', (w * 2, h * 2 + 70), (243, 246, 247))
    draw = ImageDraw.Draw(canvas)
    draw.text((12, 7), 'Sword + shield R1 | cloak + mantle | ready idle', font=font, fill=(26, 34, 38))
    for i, view in enumerate(r['views']):
        x, y = (i % 2) * w, 30 + (i // 2) * (h + 18)
        canvas.paste(panels[view, frame], (x, y))
        draw.text((x + 12, y + h), view.replace('_', ' ').title(), font=font, fill=(26, 34, 38))
    frames.append(canvas)
poster = a.out / 'Crusader_Foot_Sword_Shield_R1.png'
frames[0].save(poster)
files = [poster]
if len(frames) > 1:
    reduced = [im.resize((640, round(im.height * 640 / im.width)), Image.Resampling.LANCZOS) for im in frames]
    thumb_h = round(reduced[0].height / 4)
    sample_sheet = Image.new('RGB', (160, thumb_h * len(reduced[::5])))
    for i, im in enumerate(reduced[::5]):
        sample_sheet.paste(im.resize((160, thumb_h)), (0, i * thumb_h))
    palette = sample_sheet.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    quantized = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in reduced]
    times = [round(100 * (f - r['frames'][0]) / 30) * 10 for f in r['frames']]
    delays = [b - t for t, b in zip(times, times[1:])] + [70]
    gif_path = a.out / 'Crusader_Foot_Sword_Shield_R1.gif'
    quantized[0].save(gif_path, save_all=True, append_images=quantized[1:], loop=0,
                      duration=delays, disposal=1, optimize=False)
    gif = Image.open(gif_path)
    assert gif.n_frames == len(frames)
    for i, expected in enumerate(quantized):
        gif.seek(i)
        assert np.array_equal(np.array(gif.convert('RGB')), np.array(expected.convert('RGB')))
    files.append(gif_path)
    # All actual decoded phases, not just a first-frame GIF inspection.
    for page in range((gif.n_frames + 11) // 12):
        cell_h = round(reduced[0].height / 2)
        sheet = Image.new('RGB', (960, cell_h * 4), (243, 246, 247))
        for local in range(12):
            i = page * 12 + local
            if i >= gif.n_frames:
                break
            gif.seek(i)
            sheet.paste(gif.convert('RGB').resize((320, cell_h)), ((local % 3) * 320, (local // 3) * cell_h))
        sheet.save(a.out / f'decoded_{page:02d}.jpg', quality=95)
report = dict(candidate_sha256=r['candidate_sha256'], native_team_rgb=rgb.tolist(),
              checks=checks, files={f.name: dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest(), bytes=f.stat().st_size) for f in files},
              rendered_frames=r['frames'], cloth_baked=r['cloth_baked'], author_review='pending')
(a.out / 'media.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report['files']), flush=True)
