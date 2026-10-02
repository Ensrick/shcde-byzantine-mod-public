"""Compose actual R17 renders; preserve the R16 carrier phase cadence."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
BG = (48, 51, 58)
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 16)


def composite(path):
    im = Image.open(path).convert('RGBA')
    bg = Image.new('RGBA', im.size, BG + (255,))
    bg.alpha_composite(im)
    return bg.convert('RGB')


def comparison(stem, output):
    panels = [composite(OUT / f'{version}_{stem}.png') for version in ('before', 'after')]
    width, height = panels[0].size
    assert panels[1].size == panels[0].size
    sheet = Image.new('RGB', (width * 2, height + 28), BG)
    draw = ImageDraw.Draw(sheet)
    for i, panel in enumerate(panels):
        sheet.paste(panel, (width * i, 0))
        draw.text((width * i + 12, height + 3), ('Before', 'R17 - smaller oval quiver')[i], font=FONT, fill='white')
    sheet.save(OUT / output)


def sheets(frames):
    comparison('threequarter_draw_01', 'before_after.png')
    comparison('mouth_open', 'oval_mouth_comparison.png')
    comparison('case_close', 'case_comparison.png')
    views = ('front', 'threequarter', 'side', 'back')
    sheet = Image.new('RGB', (1440, 468), BG)
    draw = ImageDraw.Draw(sheet)
    for i, view in enumerate(views):
        sheet.paste(composite(OUT / f'after_{view}_draw_01.png'), (360 * i, 0))
        draw.text((360 * i + 12, 442), view, font=FONT, fill='white')
    sheet.save(OUT / 'turnaround.png')
    sheet = Image.new('RGB', (1080, 735), BG)
    draw = ImageDraw.Draw(sheet)
    small = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 13)
    for i, frame in enumerate(frames):
        x, y = (i % 6) * 180, (i // 6) * 245
        im = composite(OUT / f'close_{frame["block"]}_{frame["phase"]:02}.png')
        sheet.paste(im.resize((180, 220), Image.Resampling.LANCZOS), (x, y))
        draw.text((x + 7, y + 221), f'{frame["block"]} {frame["phase"]}', font=small, fill='white')
    sheet.save(OUT / 'all_phases.png')


def clips(frames):
    indices = {(f['block'], f['phase']): i for i, f in enumerate(frames)}
    order = [indices[('draw', p)] for p in [1]*4 + [2]*3 + [p for p in range(3, 9) for _ in range(2)]]
    order += [indices[('aim', 1)]]
    order += [indices[('release', p)] for p in [1,2,2,3,3,3,4,4,4,4,5,5,5,5,5,6,7,8,8,8,8,8,8]]
    update_order = [i for i in order for _ in range(3)]
    assert len(update_order) == 129
    videos = {}
    for view in ('close', 'game'):
        paths = [OUT / f'{view}_{f["block"]}_{f["phase"]:02}.png' for f in frames]
        images = [composite(p) for p in paths]
        if view == 'game':
            boxes = [Image.open(p).convert('RGBA').getbbox() for p in paths]
            box = (min(b[0] for b in boxes)-6, min(b[1] for b in boxes)-6,
                   max(b[2] for b in boxes)+6, max(b[3] for b in boxes)+6)
            images = [im.crop(box).resize(((box[2]-box[0])*4, (box[3]-box[1])*4), Image.Resampling.NEAREST) for im in images]
        assert images[0].width % 2 == 0 and images[0].height % 2 == 0
        pngs = []
        for i, im in enumerate(images):
            path = OUT / f'encode_{view}_{i:02}.png'
            im.save(path)
            pngs.append(str(path))
        grouped = []
        for i in order:
            if grouped and grouped[-1][0] == i:
                grouped[-1][1] += 75
            else:
                grouped.append([i, 75])
        time = rounded = 0
        gif_frames, durations = [], []
        for i, duration in grouped:
            time += duration
            next_rounded = round(time / 10) * 10
            gif_frames.append(images[i])
            durations.append(next_rounded - rounded)
            rounded = next_rounded
        gif = HERE / f'sentinel_quiver_shoot_{view}_r17.gif'
        gif_frames[0].save(gif, save_all=True, append_images=gif_frames[1:], duration=durations, loop=0, disposal=2)
        videos[view] = {'paths': [pngs[i] for i in update_order], 'fps': 40, 'frames': 129,
                        'size': images[0].size, 'output': str(HERE / f'sentinel_quiver_shoot_{view}_r17.mp4'),
                        'gif_duration_ms': sum(durations), 'gif_bytes': gif.stat().st_size}
    (HERE / 'encoding.json').write_text(json.dumps(videos, indent=2) + '\n')


if __name__ == '__main__':
    frames = json.loads((HERE.parent / 'shot_r16/frames.json').read_text())['frames']
    sheets(frames)
    clips(frames)
