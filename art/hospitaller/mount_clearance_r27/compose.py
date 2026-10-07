"""Native palette review loops, fixed-phase comparison and decoded inspection."""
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
p.add_argument('--before', type=Path)
p.add_argument('--revision', default='R27')
p.add_argument('--stills-only', action='store_true')
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=False)
report = json.loads((a.raw / 'render.json').read_text())
assert report['production'] and report['renderer'] == 'CYCLES'
font = ImageFont.truetype(a.font, 15)
team = np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
checks = []

def panel(raw, view, frame):
    neutral = np.array(Image.open(raw / f'neutral_{view}_{frame:03d}.png').convert('RGBA'))
    mask = np.array(Image.open(raw / f'mask_{view}_{frame:03d}.png').convert('RGBA'))
    assert np.array_equal(neutral[:, :, 3], mask[:, :, 3])
    coverage = mask[:, :, :1].astype(float) / 255
    result = neutral.copy()
    result[:, :, :3] = np.rint(neutral[:, :, :3] * (1 - coverage + coverage * team)).clip(0, 255).astype(np.uint8)
    assert np.array_equal(result[coverage[:, :, 0] == 0], neutral[coverage[:, :, 0] == 0])
    y, x = np.where(result[:, :, 3] > 0)
    margin = int(min(x.min(), y.min(), 399 - x.max(), 439 - y.max()))
    assert len(x) > 1500 and margin >= 2
    checks.append(dict(view=view, frame=frame, silhouette_pixels=len(x), margin=margin))
    canvas = Image.new('RGBA', (400, 440), (214, 222, 226, 255))
    canvas.alpha_composite(Image.fromarray(result))
    return canvas.convert('RGB')

frames, views = report['frames'], report['views']
panels = {(view, frame): panel(a.raw, view, frame) for view in views for frame in frames}
if a.stills_only:
    sheet = Image.new('RGB', (400 * len(views), 470 * len(frames)), (243, 246, 247))
    draw = ImageDraw.Draw(sheet)
    for row, frame in enumerate(frames):
        for col, view in enumerate(views):
            sheet.paste(panels[view, frame], (400 * col, 470 * row + 30))
            draw.text((400 * col + 8, 470 * row + 5), f'Unobstructed proof | {view} f{frame}', font=font, fill=(26, 34, 38))
    path = a.out / f'Crusader_Mount_{a.revision}_Unobstructed.png'
    sheet.save(path)
    (a.out / 'media.json').write_text(json.dumps(dict(candidate_sha256=report['candidate_sha256'],
        palette_sha256=sha(a.palette), frames=frames, views=views, diagnostic_only=True,
        silhouette_checks=checks, files={path.name: dict(sha256=sha(path), bytes=path.stat().st_size)}), indent=2))
    print(path.name, flush=True)
    raise SystemExit(0)
times = [round(100 * (f - frames[0]) / report['fps']) * 10 for f in frames]
durations = [b - t for t, b in zip(times, times[1:])] + [1000]
files = []
for start in range(0, len(views), 2):
    pair = views[start:start + 2]
    sequence = []
    for frame in frames:
        canvas = Image.new('RGB', (400 * len(pair), 486), (243, 246, 247))
        draw = ImageDraw.Draw(canvas)
        draw.text((12, 8), f'Mounting trial | {a.revision} | {(frame - 1) / report["fps"]:.2f}s', font=font, fill=(26, 34, 38))
        for index, view in enumerate(pair):
            canvas.paste(panels[view, frame], (400 * index, 32))
            draw.text((400 * index + 12, 467), view.replace('_', ' ').title(), font=font, fill=(26, 34, 38))
        sequence.append(canvas)
    suffix = '' if start == 0 else '_Rear_Right'
    path = a.out / f'Crusader_Mount_{a.revision}{suffix}.gif'
    sequence[0].save(path, save_all=True, append_images=sequence[1:], duration=durations, loop=0, disposal=2, optimize=False)
    gif = Image.open(path)
    assert gif.n_frames == len(frames) and path.stat().st_size < 5_000_000
    decoded = []
    for index, duration in enumerate(durations):
        gif.seek(index)
        assert gif.info['duration'] == duration
        decoded.append(gif.convert('RGB').copy())
    chosen = list(range(0, len(decoded), max(1, len(decoded) // 8)))
    if chosen[-1] != len(decoded) - 1:
        chosen.append(len(decoded) - 1)
    sheet = Image.new('RGB', (800 * 3, 486 * ((len(chosen) + 2) // 3)), (243, 246, 247))
    for index, source in enumerate(chosen):
        sheet.paste(decoded[source], ((index % 3) * 800, (index // 3) * 486))
    sheet.save(a.out / f'decoded{suffix}.png')
    files.append(path)
if a.before:
    before = json.loads((a.before / 'render.json').read_text())
    selected = before['frames']
    pair = before['views']
    sheet = Image.new('RGB', (1600, 470 * len(selected)), (243, 246, 247))
    draw = ImageDraw.Draw(sheet)
    for row, frame in enumerate(selected):
        for col, view in enumerate(pair):
            sheet.paste(panel(a.before, view, frame), (800 * col, 470 * row + 30))
            sheet.paste(panels[view, frame], (800 * col + 400, 470 * row + 30))
            draw.text((800 * col + 8, 470 * row + 5), f'Before {view} f{frame}', font=font, fill=(26, 34, 38))
            draw.text((800 * col + 408, 470 * row + 5), f'{a.revision} candidate', font=font, fill=(26, 34, 38))
    path = a.out / f'Crusader_Mount_{a.revision}_Before_After.png'
    sheet.save(path)
    files.append(path)
(a.out / 'media.json').write_text(json.dumps(dict(candidate_sha256=report['candidate_sha256'], renderer='Cycles atlas appearance',
    palette_sha256=sha(a.palette), timing='Source 24 fps; game carrier timing not verified', frames=frames, views=views,
    encoding='Decoded every GIF frame and duration; fixed-phase inspection sheets saved', silhouette_checks=checks,
    files={path.name: dict(sha256=sha(path), bytes=path.stat().st_size) for path in files}), indent=2))
print(json.dumps({path.name: path.stat().st_size for path in files}), flush=True)
