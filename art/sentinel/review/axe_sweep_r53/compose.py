"""Encode the Sentinel R53 review GIFs, decode them back, and write inspection sheets.

Plain Python with Pillow (no Blender). Inputs: the clips renders in
D:/CodexArtReviews/sentinel_axe_sweep_r53/out (swing_<view>_0001..0044.png).
Outputs next to them: one GIF per view, a front+right pair GIF, a side-by-side
with the approved Vanguard R53, decoded contact sheets, and media_audit.json here.
"""
import hashlib, json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageSequence

HERE = Path(__file__).resolve().parent
MEDIA = Path('D:/CodexArtReviews/sentinel_axe_sweep_r53')
OUT = MEDIA / 'out'
VIEWS = ('front', 'right', 'left', 'rear', 'quarter', 'game')
N, FRAME_MS = 44, 50  # 44 phases x 50 ms = R69's 2.2 s
BG = (48, 51, 58)
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 13)
R53_SHARE = HERE.parents[2] / 'vanguard/animation_review/longer_accelerating_cut_r69'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def picture(path):
    im = Image.open(path).convert('RGBA')
    bg = Image.new('RGBA', im.size, BG + (255,))
    bg.alpha_composite(im)
    return bg.convert('RGB')


def labelled(im, text):
    im = im.copy()
    ImageDraw.Draw(im).text((8, 5), text, font=FONT, fill='white')
    return im


def sheet(frames, labels, path, w=180, h=210, cols=8):
    out = Image.new('RGB', (w * cols, (h + 23) * math.ceil(len(frames) / cols)), BG)
    draw = ImageDraw.Draw(out)
    for j, frame in enumerate(frames):
        frame = frame.copy()
        frame.thumbnail((w, h))
        x, y = j % cols * w, j // cols * (h + 23)
        out.paste(frame, (x + (w - frame.width) // 2, y))
        draw.text((x + 3, y + h + 2), labels[j], font=FONT, fill='white')
    out.save(path, quality=92)


def encode(frames, dest):
    frames[0].save(dest, save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, disposal=2)
    gif = Image.open(dest)
    decoded, times, total = [], [], 0
    for i in range(gif.n_frames):
        gif.seek(i)
        times.append(total / 1000)
        decoded.append(gif.convert('RGB'))
        total += gif.info['duration']
    assert gif.n_frames == len(frames) and total == len(frames) * FRAME_MS, (dest, gif.n_frames, total)
    return decoded, times, total


def main():
    receipt = json.loads((HERE / 'preservation.json').read_text())
    records = {}
    for view in VIEWS:
        files = [OUT / f'swing_{view}_{j:04}.png' for j in range(1, N + 1)]
        assert all(p.is_file() for p in files), view
        frames = [picture(p) for p in files]
        dest = MEDIA / f'sentinel_axe_sweep_{view}_r53.gif'
        decoded, times, total = encode(frames, dest)
        sh = OUT / f'decoded_{view}_complete.jpg'
        sheet(decoded, [f'{view} {t:.2f}s' for t in times], sh)
        records[view] = {'path': dest.name, 'sha256': sha(dest), 'decoded_frames': len(decoded),
                         'duration_ms': total, 'sheet': sh.name}
    # Front + right pair, the format the author has been reviewing.
    pairs = []
    for j in range(1, N + 1):
        a = picture(OUT / f'swing_front_{j:04}.png')
        b = picture(OUT / f'swing_right_{j:04}.png')
        pair = Image.new('RGB', (a.width + b.width, a.height + 24), BG)
        pair.paste(a, (0, 24))
        pair.paste(b, (a.width, 24))
        d = ImageDraw.Draw(pair)
        d.text((8, 5), 'Sentinel horizontal axe swing R53 - front', font=FONT, fill='white')
        d.text((a.width + 8, 5), 'right side', font=FONT, fill='white')
        pairs.append(pair)
    dest = MEDIA / 'sentinel_axe_sweep_r53.gif'
    encode(pairs, dest)
    records['pair'] = {'path': dest.name, 'sha256': sha(dest), 'duration_ms': N * FRAME_MS}
    # Side by side with the approved Vanguard R53 three-quarter GIF (24 frames, 1.6 s).
    vg = R53_SHARE / 'vanguard_longer_accelerating_cut_threequarter.gif'
    if vg.is_file():
        src = [f.convert('RGB').copy() for f in ImageSequence.Iterator(Image.open(vg))]
        both = []
        for j in range(N):
            left = src[min(len(src) - 1, round(j * len(src) / N))].copy()
            left.thumbnail((360, 420))
            right = picture(OUT / f'swing_quarter_{j + 1:04}.png')
            frame = Image.new('RGB', (360 + right.width, max(left.height, right.height) + 24), BG)
            frame.paste(left, (0, 24))
            frame.paste(right, (360, 24))
            d = ImageDraw.Draw(frame)
            d.text((8, 5), 'Vanguard R69', font=FONT, fill='white')
            d.text((368, 5), 'Sentinel R53 (same motion, axe)', font=FONT, fill='white')
            both.append(frame)
        dest = MEDIA / 'sentinel_vs_vanguard_r53.gif'
        encode(both, dest)
        records['vs_vanguard'] = {'path': dest.name, 'sha256': sha(dest), 'source': vg.name, 'source_sha256': sha(vg)}
    # Fixed-phase proof grid: every view at six phases.
    cols = (1, 9, 14, 19, 24, 34)
    proof = Image.new('RGB', (6 * 180, len(VIEWS) * 234), BG)
    d = ImageDraw.Draw(proof)
    for row, view in enumerate(VIEWS):
        for col, j in enumerate(cols):
            im = picture(OUT / f'swing_{view}_{j:04}.png')
            im.thumbnail((180, 210))
            x, y = col * 180, row * 234
            proof.paste(im, (x + (180 - im.width) // 2, y))
            d.text((x + 3, y + 212), f'{view} {(j - 1) * FRAME_MS / 1000:.2f}s', font=FONT, fill='white')
    proof.save(OUT / 'fixed_views_cycle.jpg', quality=92)
    (HERE / 'media_audit.json').write_text(json.dumps({
        'candidate_sha256': receipt['candidate_sha256'], 'media': records,
        'coverage': f'{N} saved-action phases per view, uniform {FRAME_MS} ms; GIFs re-decoded and frame '
                    'count/duration asserted. Static decoded sheets need inspection; not live game playback.'},
        indent=2) + '\n', encoding='utf-8')
    print('R53 COMPOSE', {k: v['path'] for k, v in records.items()})


if __name__ == '__main__':
    main()
