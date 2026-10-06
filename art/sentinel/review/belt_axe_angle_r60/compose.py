"""Encode the R60 angled belt axe review (lowered, tilted out to rest on the skirt): idle stills sheet, walk and level-shot GIFs, decoded sheets.

Plain Python with Pillow. Reads D:/CodexArtReviews/sentinel_belt_axe_angle_r60/out.
"""
import hashlib, json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
MEDIA = Path('D:/CodexArtReviews/sentinel_belt_axe_angle_r60')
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


def row(files, titles):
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
    stills = [picture(OUT / f'idle_{v}_0001.png') for v in views]
    sheet(stills, [f'relaxed idle {v}' for v in views], MEDIA / 'sentinel_belt_axe_angle_idle_r60.jpg', w=360, h=420, cols=5)
    rec['idle_sheet'] = {'path': 'sentinel_belt_axe_angle_idle_r60.jpg'}
    # Walk: 40 samples over 1.2 s (R52 preview timing).
    n = 40
    times = [j * 1.2 / n for j in range(n)]
    delays = durations(times, 1.2)
    frames = [row([OUT / f'walk_{v}_{j + 1:04}.png' for v in ('front', 'right', 'quarter')],
                  ['Sentinel walk, belt axe angled - front', 'right side', 'three-quarter']) for j in range(n)]
    rec['walk'] = {'path': 'sentinel_belt_axe_angle_walk_r60.gif', 'ms': encode(frames, delays, MEDIA / 'sentinel_belt_axe_angle_walk_r60.gif')}
    fr = [picture(OUT / f'walk_game_{j + 1:04}.png') for j in range(n)]
    rec['walk_game'] = {'path': 'sentinel_belt_axe_angle_walk_game_r60.gif', 'ms': encode(fr, delays, MEDIA / 'sentinel_belt_axe_angle_walk_game_r60.gif')}
    for v in ('front', 'right', 'quarter', 'game'):
        sheet([picture(OUT / f'walk_{v}_{j + 1:04}.png') for j in range(n)], [f'walk {v} {t:.2f}s' for t in times],
              OUT / f'decoded_walk_{v}.jpg')
    inputs = json.loads((HERE / 'shot_inputs.json').read_text()) if (HERE / 'shot_inputs.json').is_file() else None
    if inputs:
        idx = inputs['frames_60fps']
        times = [i / 60 for i in idx]
        total = times[-1] + (times[-1] - times[-2])
        delays = durations(times, total)
        k = len(idx)
        frames = [row([OUT / f'shot_quarter_{j + 1:04}.png', OUT / f'shot_right_{j + 1:04}.png'],
                      ['Level shot R27, belt axe angled - three-quarter', 'side']) for j in range(k)]
        rec['shot'] = {'path': 'sentinel_belt_axe_angle_shot_r60.gif', 'ms': encode(frames, delays, MEDIA / 'sentinel_belt_axe_angle_shot_r60.gif')}
        fr = [picture(OUT / f'shot_game_{j + 1:04}.png') for j in range(k)]
        rec['shot_game'] = {'path': 'sentinel_belt_axe_angle_shot_game_r60.gif',
                            'ms': encode(fr, delays, MEDIA / 'sentinel_belt_axe_angle_shot_game_r60.gif')}
        for v in ('quarter', 'front', 'right'):
            sheet([picture(OUT / f'shot_{v}_{j + 1:04}.png') for j in range(k)], [f'shot {v} {t:.2f}s' for t in times],
                  OUT / f'decoded_shot_{v}.jpg')
    # Celebrate R54 with the belt axe: 12 phases played 1-12-1 at 75 ms (native table pump shape).
    order = list(range(1, 13)) + list(range(11, 1, -1))
    frames = [row([OUT / f'cel_{v}_{k:04}.png' for v in ('front', 'right', 'quarter')],
                  ['Celebrate R54 with the belt axe - front', 'right side', 'three-quarter']) for k in order]
    rec['celebrate'] = {'path': 'sentinel_belt_axe_angle_celebrate_r60.gif',
                        'ms': encode(frames, durations([j * 0.075 for j in range(len(frames))], 0.075 * len(frames)),
                                      MEDIA / 'sentinel_belt_axe_angle_celebrate_r60.gif')}
    # Before (R59) / after (R60): level-shot frames where R59's haft went into the skirt.
    old_out = Path('D:/CodexArtReviews/sentinel_belt_axe_low_r59/out')
    picks = (('quarter', 5), ('right', 5), ('quarter', 30), ('right', 30))
    top = row([old_out / f'shot_{v}_{k:04}.png' for v, k in picks], ['Before (R59): into the skirt', '', '', ''])
    bottom = row([OUT / f'shot_{v}_{k:04}.png' for v, k in picks], ['Now: angled, resting on it', '', '', ''])
    both = Image.new('RGB', (top.width, top.height + bottom.height), BG)
    both.paste(top, (0, 0))
    both.paste(bottom, (0, top.height))
    both.save(MEDIA / 'sentinel_belt_axe_angle_before_after_r60.jpg', quality=92)
    rec['before_after'] = {'path': 'sentinel_belt_axe_angle_before_after_r60.jpg'}
    for r in rec.values():
        r['sha256'] = sha(MEDIA / r['path'])
    (HERE / 'media_audit.json').write_text(json.dumps({'media': rec, 'coverage': 'All rendered samples per view; GIF frame counts '
                                                       'and total durations asserted after encoding. Static sheets need inspection.'},
                                                      indent=2) + '\n', encoding='utf-8', newline='\n')
    print('R60 COMPOSE', {k: v['path'] for k, v in rec.items()})


if __name__ == '__main__':
    main()
