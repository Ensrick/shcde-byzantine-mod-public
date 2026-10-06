"""Sentinel R54 celebrate review: GIFs in the native Archer table order, plus a phase sheet.

The game plays art/sentinel/celebrate_table.json (155 entries, 3 updates each at 40 Hz,
so 75 ms per entry). Reads D:/CodexArtReviews/sentinel_celebrate_r54/out/cel_<view>_00NN.png.
"""
import hashlib, json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
MEDIA = Path('D:/CodexArtReviews/sentinel_celebrate_r54')
OUT = MEDIA / 'out'
TABLE = json.loads((HERE.parents[1] / 'celebrate_table.json').read_text('utf8'))['phases']
ENTRY_MS = 75
BG = (48, 51, 58)
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 13)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def picture(path):
    im = Image.open(path).convert('RGBA')
    bg = Image.new('RGBA', im.size, BG + (255,))
    bg.alpha_composite(im)
    return bg.convert('RGB')


def runs(table):
    """Consecutive identical phases as (phase, entries); GIF encoders merge equal frames anyway."""
    out = []
    for k in table:
        if out and out[-1][0] == k:
            out[-1][1] += 1
        else:
            out.append([k, 1])
    return out


RUNS = runs(TABLE)


def delays():
    ends = [0]
    for _, n in RUNS:
        ends.append(ends[-1] + n)
    marks = [round(e * ENTRY_MS / 10) for e in ends]
    return [10 * (b - a) for a, b in zip(marks, marks[1:])]


def encode(frames, dest):
    d = delays()
    frames[0].save(dest, save_all=True, append_images=frames[1:], duration=d, loop=0, disposal=2)
    gif = Image.open(dest)
    total = 0
    for i in range(gif.n_frames):
        gif.seek(i)
        total += gif.info['duration']
    assert gif.n_frames == len(frames) and total == sum(d)
    return total


def main():
    assert len(TABLE) == 155
    rec = {}
    phase = {v: {k: picture(OUT / f'cel_{v}_{k:04}.png') for k in range(1, 13)} for v in ('front', 'right', 'left', 'rear', 'quarter', 'game')}
    for v in ('quarter', 'game'):
        name = f'sentinel_celebrate_{v}_r54.gif'
        rec[v] = {'path': name, 'ms': encode([phase[v][k] for k, _ in RUNS], MEDIA / name)}
    pairs = []
    for k, _ in RUNS:
        a, b = phase['front'][k], phase['right'][k]
        im = Image.new('RGB', (a.width + b.width, a.height + 24), BG)
        im.paste(a, (0, 24))
        im.paste(b, (a.width, 24))
        d = ImageDraw.Draw(im)
        d.text((8, 5), f'Sentinel celebrate R54 - front (phase {k})', font=FONT, fill='white')
        d.text((a.width + 8, 5), 'right side', font=FONT, fill='white')
        pairs.append(im)
    rec['pair'] = {'path': 'sentinel_celebrate_r54.gif', 'ms': encode(pairs, MEDIA / 'sentinel_celebrate_r54.gif')}
    views = ('front', 'right', 'left', 'rear', 'quarter', 'game')
    w, h = 180, 210
    sheet = Image.new('RGB', (w * 12, (h + 22) * len(views)), BG)
    d = ImageDraw.Draw(sheet)
    for r, v in enumerate(views):
        for k in range(1, 13):
            im = phase[v][k].copy()
            im.thumbnail((w, h))
            x, y = (k - 1) * w, r * (h + 22)
            sheet.paste(im, (x + (w - im.width) // 2, y))
            d.text((x + 3, y + h + 2), f'{v} phase {k}', font=FONT, fill='white')
    sheet.save(MEDIA / 'sentinel_celebrate_phases_r54.jpg', quality=92)
    rec['sheet'] = {'path': 'sentinel_celebrate_phases_r54.jpg'}
    for r in rec.values():
        r['sha256'] = sha(MEDIA / r['path'])
    (HERE / 'media_audit.json').write_text(json.dumps({'media': rec, 'table_entries': len(TABLE), 'entry_ms': ENTRY_MS,
                                                       'coverage': 'All 12 phases in six views; GIFs follow the native 155-entry table, re-decoded.'},
                                                      indent=2) + '\n', encoding='utf-8')
    print('R54 COMPOSE', rec)


if __name__ == '__main__':
    main()
