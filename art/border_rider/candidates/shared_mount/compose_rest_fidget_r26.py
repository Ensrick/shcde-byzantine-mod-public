"""Compose original Cycles frames at the existing carrier table's timing."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
OUT = Path(__file__).resolve().parents[2] / 'review/rest_fidget_r26'
manifest = json.loads((OUT / 'manifest.json').read_text())
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 18)
for view in ('game', 'close'):
    frames = {}
    for phase in manifest['phases_rendered']:
        raw = Image.open(OUT / 'frames' / view / f'{phase:02d}.png').convert('RGBA')
        bg = Image.new('RGBA', (raw.width, raw.height + 36), (45, 48, 52, 255))
        bg.alpha_composite(raw)
        ImageDraw.Draw(bg).text((10, raw.height + 5), 'R26 relaxed idle — ' + ('sprite camera' if view == 'game' else 'close review'), font=font, fill='white')
        frames[phase] = bg.convert('RGB')
    # Use one palette for the whole clip to avoid frame-to-frame color flicker.
    palette_strip = Image.new('RGB', (128 * len(frames), 128))
    for index, frame in enumerate(frames.values()):
        palette_strip.paste(frame.resize((128, 128)), (index * 128, 0))
    palette = palette_strip.quantize(colors=255)
    # Start the review at the first moving entry so the author sees motion
    # immediately. This rotates playback of the same loop, not the game table.
    table = manifest['idle_table']
    start = next(i for i, p in enumerate(table) if p != table[0])
    playback = table[start:] + table[:start]
    ordered = [frames[p].quantize(palette=palette, dither=Image.Dither.NONE) for p in playback]
    ordered[0].save(OUT / f'{view}_idle.gif', save_all=True, append_images=ordered[1:],
                    duration=manifest['entry_duration_ms'], loop=0, disposal=2, optimize=False)
    tile = 216
    sheet = Image.new('RGB', (tile * 6, (tile + 26) * 4), (45, 48, 52))
    for index, (phase, frame) in enumerate(frames.items()):
        x, y = (index % 6) * tile, (index // 6) * (tile + 26)
        sheet.paste(frame.crop((0, 0, frame.width, frame.width)).resize((tile, tile)), (x, y))
        ImageDraw.Draw(sheet).text((x + 6, y + tile + 3), f'Phase {phase}', font=font, fill='white')
    sheet.save(OUT / f'{view}_contact_sheet.jpg', quality=94)
    with Image.open(OUT / f'{view}_idle.gif') as check:
        total = 0
        for index in range(check.n_frames):
            check.seek(index)
            total += check.info['duration']
        assert total == manifest['duration_ms'], (view, total)
    print(view, total, 'ms', (OUT / f'{view}_idle.gif').stat().st_size, 'bytes')
