"""Encode the R52 belt-axe review: idle stills sheet, walk and level-shot GIFs, decoded sheets.

Plain Python with Pillow. Reads D:/CodexArtReviews/sentinel_belt_axe_r52/out.
"""
import hashlib, json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
MEDIA = Path('D:/CodexArtReviews/sentinel_belt_axe_r52')
OUT = MEDIA / 'out'
BG = (48, 51, 58)
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 13)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def picture(path):
    im = Image.open(path).convert('RGBA')
    bg = Image.new('RGBA', im.size, BG + (255,))
    bg.alpha_composite(im)
    return bg.convert('RGB')


def sheet(frames, labels, path, w=180, h=210, cols=8):
    out = Image.new('RGB', (w * cols, (h + 23) * math.ceil(len(frames) / cols)), BG)
    d = ImageDraw.Draw(out)
    for j, fr in enumerate(frames):
        fr = fr.copy()
        fr.thumbnail((w, h))
        x, y = j % cols * w, j // cols * (h + 23)
        out.paste(fr, (x + (w - fr.width) // 2, y))
        d.text((x + 3, y + h + 2), labels[j], font=FONT, fill='white')
    out.save(path, quality=92)


def durations(times_s, total_s):
    """GIF delays in 10 ms units with error diffusion, summing to total_s."""
    marks = [round(t * 100) for t in times_s] + [round(total_s * 100)]
    return [10 * (b - a) for a, b in zip(marks, marks[1:])]


def encode(frames, delays, dest):
    frames[0].save(dest, save_all=True, append_images=frames[1:], duration=delays, loop=0, disposal=2)
    gif = Image.open(dest)
    total = 0
    for i in range(gif.n_frames):
        gif.seek(i)
        total += gif.info['duration']
    assert gif.n_frames == len(frames) and total == sum(delays), (dest, gif.n_frames, total)
    return total


def pair(files, titles):
    ims = [picture(p) for p in files]
    out = Image.new('RGB', (sum(i.width for i in ims), ims[0].height + 24), BG)
    x = 0
    d = ImageDraw.Draw(out)
    for im, t in zip(ims, titles):
        out.paste(im, (x, 24))
        d.text((x + 8, 5), t, font=FONT, fill='white')
        x += im.width
    return out


def main():
    rec = {}
    views = ('front', 'right', 'left', 'rear', 'quarter')
    stills = [picture(OUT / f'idle3_{v}_0001.png') for v in views]
    sheet(stills, [f'relaxed idle {v}' for v in views], MEDIA / 'sentinel_belt_axe_idle_r52.jpg', w=360, h=420, cols=5)
    rec['idle_sheet'] = 'sentinel_belt_axe_idle_r52.jpg'
    # Walk: 40 samples over 1.2 s.
    n = 40
    times = [j * 1.2 / n for j in range(n)]
    delays = durations(times, 1.2)
    frames = [pair([OUT / f'walk3_front_{j + 1:04}.png', OUT / f'walk3_right_{j + 1:04}.png'],
                   ['Sentinel walk, belt axe R52 - front', 'right side']) for j in range(n)]
    rec['walk'] = {'path': 'sentinel_belt_axe_walk_r52.gif', 'ms': encode(frames, delays, MEDIA / 'sentinel_belt_axe_walk_r52.gif')}
    for v in ('quarter', 'game'):
        fr = [picture(OUT / f'walk3_{v}_{j + 1:04}.png') for j in range(n)]
        name = f'sentinel_belt_axe_walk_{v}_r52.gif'
        rec['walk_' + v] = {'path': name, 'ms': encode(fr, delays, MEDIA / name)}
        sheet(fr, [f'walk {v} {t:.2f}s' for t in times], OUT / f'decoded_walk_{v}.jpg')
    sheet([picture(OUT / f'walk3_right_{j + 1:04}.png') for j in range(n)], [f'walk right {t:.2f}s' for t in times],
          OUT / 'decoded_walk_right.jpg')
    # Level shot: R27 native 60 fps frames, every 4th.
    inputs = json.loads((HERE / 'shot_inputs.json').read_text()) if (HERE / 'shot_inputs.json').is_file() else None
    if inputs:
        idx = inputs['frames_60fps']
        times = [i / 60 for i in idx]
        total = times[-1] + (times[-1] - times[-2])
        delays = durations(times, total)
        k = len(idx)
        frames = [pair([OUT / f'shot_quarter_{j + 1:04}.png', OUT / f'shot_right_{j + 1:04}.png'],
                       ['Level shot R27 with belt axe - three-quarter', 'side']) for j in range(k)]
        rec['shot'] = {'path': 'sentinel_belt_axe_shot_r52.gif', 'ms': encode(frames, delays, MEDIA / 'sentinel_belt_axe_shot_r52.gif')}
        fr = [picture(OUT / f'shot_game_{j + 1:04}.png') for j in range(k)]
        rec['shot_game'] = {'path': 'sentinel_belt_axe_shot_game_r52.gif',
                            'ms': encode(fr, delays, MEDIA / 'sentinel_belt_axe_shot_game_r52.gif')}
        for v in ('quarter', 'front', 'right'):
            sheet([picture(OUT / f'shot_{v}_{j + 1:04}.png') for j in range(k)], [f'shot {v} {t:.2f}s' for t in times],
                  OUT / f'decoded_shot_{v}.jpg')
    for r in rec.values():
        if isinstance(r, dict):
            r['sha256'] = sha(MEDIA / r['path'])
    (HERE / 'media_audit.json').write_text(json.dumps({'media': rec, 'coverage': 'All rendered samples per view; GIF frame counts '
                                                       'and total durations asserted after encoding. Static sheets need inspection.'},
                                                      indent=2) + '\n', encoding='utf-8')
    print('R52 COMPOSE', rec)


if __name__ == '__main__':
    main()
