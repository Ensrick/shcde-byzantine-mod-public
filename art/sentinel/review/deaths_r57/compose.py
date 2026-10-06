"""Sentinel R57 deaths review: 24 native phases at 75 ms (Archer death timing), then the corpse
held 1.5 s before the loop restarts; four-view and game-view GIFs per death, plus phase sheets."""
import hashlib, json
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
MEDIA = Path('D:/CodexArtReviews/sentinel_deaths_r57')
OUT = MEDIA / 'out'
MS = 75
HOLD = 1500
BG = (48, 51, 58)
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 13)
VIEWS = ('front', 'right', 'quarter', 'left')
TITLE = {'melee': 'Sentinel melee death (axe and shield)', 'arrow': 'Sentinel arrow death (bow)'}


def picture(path):
    im = Image.open(path).convert('RGBA')
    bg = Image.new('RGBA', im.size, BG + (255,))
    bg.alpha_composite(im)
    return bg.convert('RGB')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def encode(frames, durations, dest):
    """Pillow merges identical neighbours, so collapse runs first and keep the timing."""
    runs = []
    for im, ms in zip(frames, durations):
        if runs and ImageChops.difference(runs[-1][0], im).getbbox() is None:
            runs[-1][1] += ms
        else:
            runs.append([im, ms])
    runs[0][0].save(dest, save_all=True, append_images=[r[0] for r in runs[1:]],
                    duration=[r[1] for r in runs], loop=0, disposal=2)
    gif = Image.open(dest)
    assert gif.n_frames == len(runs)
    return sum(r[1] for r in runs)


def quad(kind, k):
    ims = [picture(OUT / f'{kind}_{v}_{k:04}.png') for v in VIEWS]
    w, h = ims[0].size
    im = Image.new('RGB', (w * 2, h * 2 + 24), BG)
    for i, x in enumerate(ims):
        im.paste(x, ((i % 2) * w, 24 + (i // 2) * h))
    d = ImageDraw.Draw(im)
    d.text((8, 5), f'{TITLE[kind]} - phase {k}/24 - front, right / quarter, left', font=FONT, fill='white')
    return im


def main():
    rec = {}
    phases = list(range(1, 25))
    times = [MS] * 23 + [HOLD]
    for kind in ('melee', 'arrow'):
        name = f'sentinel_death_{kind}_r57.gif'
        rec[kind] = {'path': name, 'ms': encode([quad(kind, k) for k in phases], times, MEDIA / name)}
        name = f'sentinel_death_{kind}_game_r57.gif'
        rec[kind + '_game'] = {'path': name, 'ms': encode([picture(OUT / f'{kind}_game_{k:04}.png') for k in phases],
                                                          times, MEDIA / name)}
        views = VIEWS + ('game',)
        w, h = 160, 130
        sheet = Image.new('RGB', (w * 12, (h + 20) * len(views) * 2), BG)
        d = ImageDraw.Draw(sheet)
        for r, v in enumerate(views):
            for k in phases:
                im = picture(OUT / f'{kind}_{v}_{k:04}.png')
                im.thumbnail((w, h))
                x, y = ((k - 1) % 12) * w, ((k - 1) // 12 * len(views) + r) * (h + 20)
                sheet.paste(im, (x + (w - im.width) // 2, y))
                d.text((x + 3, y + h + 1), f'{v} {k}', font=FONT, fill='white')
        name = f'sentinel_death_{kind}_phases_r57.jpg'
        sheet.save(MEDIA / name, quality=92)
        rec[kind + '_sheet'] = {'path': name}
    for r in rec.values():
        r['sha256'] = sha(MEDIA / r['path'])
    (HERE / 'media_audit.json').write_text(json.dumps({'media': rec, 'ms_per_phase': MS, 'corpse_hold_ms': HOLD,
                                                       'coverage': 'Both deaths, all 24 phases in front, right, quarter, '
                                                                   'left and game views.'}, indent=2) + '\n',
                                           encoding='utf-8', newline='\n')
    print('R57 COMPOSE', {k: v['path'] for k, v in rec.items()})


if __name__ == '__main__':
    main()
