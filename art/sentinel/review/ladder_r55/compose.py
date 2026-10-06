"""Sentinel R55 ladder review: climb up (phases 1-12) and down (12-1), 200 ms per phase
(8 updates at 40 Hz, the Archer CLIMB timing), one rung per loop; plus a phase sheet."""
import hashlib, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
MEDIA = Path('D:/CodexArtReviews/sentinel_ladder_r55')
OUT = MEDIA / 'out'
MS = 200
BG = (48, 51, 58)
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 13)


def picture(path):
    im = Image.open(path).convert('RGBA')
    bg = Image.new('RGBA', im.size, BG + (255,))
    bg.alpha_composite(im)
    return bg.convert('RGB')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def encode(frames, dest):
    frames[0].save(dest, save_all=True, append_images=frames[1:], duration=MS, loop=0, disposal=2)
    gif = Image.open(dest)
    assert gif.n_frames == len(frames)
    return gif.n_frames * MS


def pair(k, title):
    a, b = picture(OUT / f'lad_rear_{k:04}.png'), picture(OUT / f'lad_right_{k:04}.png')
    im = Image.new('RGB', (a.width + b.width, a.height + 24), BG)
    im.paste(a, (0, 24))
    im.paste(b, (a.width, 24))
    d = ImageDraw.Draw(im)
    d.text((8, 5), f'{title} - rear (phase {k})', font=FONT, fill='white')
    d.text((a.width + 8, 5), 'side', font=FONT, fill='white')
    return im


def main():
    up, down = list(range(1, 13)), list(range(12, 0, -1))
    rec = {}
    rec['up'] = {'path': 'sentinel_ladder_up_r55.gif', 'ms': encode([pair(k, 'Sentinel ladder climb up') for k in up], MEDIA / 'sentinel_ladder_up_r55.gif')}
    rec['down'] = {'path': 'sentinel_ladder_down_r55.gif', 'ms': encode([pair(k, 'Sentinel ladder climb down') for k in down], MEDIA / 'sentinel_ladder_down_r55.gif')}
    for v in ('rquarter', 'game'):
        name = f'sentinel_ladder_up_{v}_r55.gif'
        rec['up_' + v] = {'path': name, 'ms': encode([picture(OUT / f'lad_{v}_{k:04}.png') for k in up], MEDIA / name)}
    views = ('rear', 'right', 'left', 'rquarter', 'game')
    w, h = 180, 210
    sheet = Image.new('RGB', (w * 12, (h + 22) * len(views)), BG)
    d = ImageDraw.Draw(sheet)
    for r, v in enumerate(views):
        for k in up:
            im = picture(OUT / f'lad_{v}_{k:04}.png')
            im.thumbnail((w, h))
            x, y = (k - 1) * w, r * (h + 22)
            sheet.paste(im, (x + (w - im.width) // 2, y))
            d.text((x + 3, y + h + 2), f'{v} {k}', font=FONT, fill='white')
    sheet.save(MEDIA / 'sentinel_ladder_phases_r55.jpg', quality=92)
    rec['sheet'] = {'path': 'sentinel_ladder_phases_r55.jpg'}
    for r in rec.values():
        r['sha256'] = sha(MEDIA / r['path'])
    (HERE / 'media_audit.json').write_text(json.dumps({'media': rec, 'ms_per_phase': MS,
                                                       'coverage': 'All 12 phases in five views; up 1-12 and down 12-1, one rung per loop (the loop restart drops one rung).'},
                                                      indent=2) + '\n', encoding='utf-8')
    print('R55 COMPOSE', {k: v['path'] for k, v in rec.items()})


if __name__ == '__main__':
    main()
