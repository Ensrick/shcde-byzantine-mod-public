"""Full-rate native-palette GIFs with stable colours and decoded pixel checks."""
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
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
render = json.loads((a.raw / 'render.json').read_text())
assert render['production'] and render['renderer'] == 'CYCLES'
assert render['frames'] == list(range(1, 145)) and render['fps'] == 24
assert render['views'] == ['front_left', 'left', 'back_left', 'right']
team = np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
font = ImageFont.truetype(a.font, 15)
checks, panels = [], {}
for view in render['views']:
    for frame in render['frames']:
        neutral = np.array(Image.open(a.raw / f'neutral_{view}_{frame:03d}.png').convert('RGBA'))
        mask = np.array(Image.open(a.raw / f'mask_{view}_{frame:03d}.png').convert('RGBA'))
        assert np.array_equal(neutral[:, :, 3], mask[:, :, 3])
        coverage = mask[:, :, :1] / 255.
        tinted = neutral.copy()
        tinted[:, :, :3] = np.rint(neutral[:, :, :3] * (1 - coverage + coverage * team)).clip(0, 255).astype(np.uint8)
        assert np.array_equal(tinted[coverage[:, :, 0] == 0], neutral[coverage[:, :, 0] == 0])
        y, x = np.where(tinted[:, :, 3] > 0)
        margin = int(min(x.min(), y.min(), 399 - x.max(), 439 - y.max()))
        assert len(x) > 1500 and margin >= 2
        checks.append(dict(view=view, frame=frame, silhouette_pixels=len(x), margin=margin))
        canvas = Image.new('RGBA', (400, 440), (214, 222, 226, 255))
        canvas.alpha_composite(Image.fromarray(tinted))
        panels[view, frame] = canvas.convert('RGB')
times = [round(100 * (f - 1) / 24) * 10 for f in render['frames']]
durations = [b - t for t, b in zip(times, times[1:])] + [1000]
files = {}
for pair, suffix in ((render['views'][:2], ''), (render['views'][2:], '_Rear_Right')):
    frames = []
    for frame in render['frames']:
        canvas = Image.new('RGB', (800, 486), (243, 246, 247))
        draw = ImageDraw.Draw(canvas)
        draw.text((12, 8), f'Dismount R34 | frame {frame:03d} | {(frame - 1) / 24:.2f}s', font=font, fill=(26, 34, 38))
        for index, view in enumerate(pair):
            canvas.paste(panels[view, frame], (400 * index, 32))
            draw.text((400 * index + 12, 467), view.replace('_', ' ').title(), font=font, fill=(26, 34, 38))
        frames.append(canvas)
    samples = list(range(0, 144, 12)) + [143]
    sheet = Image.new('RGB', (200, len(samples) * 122))
    for index, frame in enumerate(samples):
        sheet.paste(frames[frame].resize((200, 122)), (0, index * 122))
    palette = sheet.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    encoded = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    path = a.out / f'Crusader_Dismount_R34{suffix}.gif'
    encoded[0].save(path, save_all=True, append_images=encoded[1:], duration=durations,
                    loop=0, disposal=1, optimize=True, palette=palette.getpalette())
    gif = Image.open(path)
    assert gif.n_frames == 144 and path.stat().st_size < 5_000_000
    errors = []
    for index, duration in enumerate(durations):
        gif.seek(index)
        decoded = np.array(gif.convert('RGB'))
        expected = np.array(encoded[index].convert('RGB'))
        assert gif.info['duration'] == duration and np.array_equal(decoded, expected), 'GIF disposal/timing regression'
        errors.append(float(np.abs(decoded.astype(float) - np.array(frames[index]).astype(float)).mean()))
    files[path.name] = dict(sha256=sha(path), bytes=path.stat().st_size, frames=144,
                           mean_palette_error_rgb=float(np.mean(errors)),
                           maximum_frame_mean_palette_error_rgb=max(errors))
report = dict(candidate_sha256=render['candidate_sha256'], palette_sha256=sha(a.palette),
    native_team_rgb=team.tolist(), frames=render['frames'], views=render['views'], fps=24,
    durations_ms=durations, total_ms=sum(durations), silhouette_checks=checks, files=files,
    encoding='Global256-colour palette, lossless decoded check against quantized input; every source frame retained',
    limitations=['GIF100ths timing alternates40/50ms around24fps', 'Game/native carrier timing untested'])
(a.out / 'media.json').write_text(json.dumps(report, indent=2) + '\n')
print('R34_FULL_RATE_GIFS', json.dumps(files), flush=True)
