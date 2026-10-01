"""Matched native-scale comparison and close loop, original Cycles frames."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
OUT = Path(__file__).resolve().parents[2] / 'review/rest_fidget_r28'
manifest = json.loads((OUT / 'manifest.json').read_text())
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 18)
table = manifest['idle_table']
start = next(i for i, p in enumerate(table) if p != table[0])
playback = table[start:] + table[:start]
boxes = [Image.open(p).getchannel('A').getbbox() for label in ('before', 'after') for p in (OUT / 'frames' / label).glob('*.png')]
left, top = min(b[0] for b in boxes), min(b[1] for b in boxes)
right, bottom = max(b[2] for b in boxes), max(b[3] for b in boxes)
pane_width = max(200, right - left + 20)
crop_left = int((left + right - pane_width) / 2)
crop = (crop_left, top - 10, crop_left + pane_width, bottom + 10)
pane_height = crop[3] - crop[1]
for view in ('native_comparison', 'close'):
    frames = {}
    for phase in manifest['phases_rendered']:
        width, height = (pane_width * 2, pane_height + 36) if view == 'native_comparison' else (432, 468)
        bg = Image.new('RGBA', (width, height), (45, 48, 52, 255))
        if view == 'native_comparison':
            for col, label in enumerate(('before', 'after')):
                bg.alpha_composite(Image.open(OUT / 'frames' / label / f'{phase:02d}.png').convert('RGBA').crop(crop), (col * pane_width, 0))
                ImageDraw.Draw(bg).text((col * pane_width + 12, pane_height + 6), 'R27: previous' if col == 0 else 'R28: bow fidget', font=font, fill='white')
        else:
            bg.alpha_composite(Image.open(OUT / 'frames/close' / f'{phase:02d}.png').convert('RGBA'))
            ImageDraw.Draw(bg).text((12, 438), 'R28: bow fidget resting idle', font=font, fill='white')
        frames[phase] = bg.convert('RGB')
    strip = Image.new('RGB', (width * len(frames), height))
    for index, frame in enumerate(frames.values()):
        strip.paste(frame, (index * width, 0))
    palette = strip.quantize(colors=255)
    ordered = [frames[p].quantize(palette=palette, dither=Image.Dither.NONE) for p in playback]
    dest = OUT / f'{view}_idle.gif'
    ordered[0].save(dest, save_all=True, append_images=ordered[1:], duration=150, loop=0, disposal=2, optimize=False)
    with Image.open(dest) as check:
        duration = 0
        for index in range(check.n_frames):
            check.seek(index)
            duration += check.info['duration']
        assert duration == manifest['duration_ms']
    tile_width = width if view == 'native_comparison' else 216
    tile_height = height if view == 'native_comparison' else 234
    sheet = Image.new('RGB', (tile_width * 4, (tile_height + 26) * 6), (45, 48, 52))
    for index, (phase, frame) in enumerate(frames.items()):
        x, y = (index % 4) * tile_width, (index // 4) * (tile_height + 26)
        sheet.paste(frame.resize((tile_width, tile_height)), (x, y))
        ImageDraw.Draw(sheet).text((x + 5, y + tile_height), f'Phase {phase}', font=font, fill='white')
    sheet.save(OUT / f'{view}_contact_sheet.jpg', quality=95)
    print(dest.name, duration, 'ms', dest.stat().st_size, 'bytes')
