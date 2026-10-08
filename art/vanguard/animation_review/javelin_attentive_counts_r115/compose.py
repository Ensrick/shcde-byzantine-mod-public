"""Matched reduced-count previews, complete phases and decoded timing checks."""
import json
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops

HERE = Path(__file__).resolve().parent
root = Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-attentive-counts-r115/review')
root.mkdir(parents=True, exist_ok=True)
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 15)
for view in sys.argv[1:] or ('front_quarter', 'sword_side'):
    receipts = {}
    for count in (2, 1):
        m = json.loads((HERE / f'manifest{count}.json').read_text())
        checks = json.loads((HERE / f'saved_checks{count}.json').read_text())
        r = json.loads((HERE / f'count{count}_{view}_receipt.json').read_text())
        assert checks['gates_passed'] and checks['sha256'] == m['sha256'] == r['scene_sha256']
        receipts[count] = r
    assert receipts[1]['frames'] == receipts[2]['frames']
    assert all(receipts[1][k] == receipts[2][k] for k in ('camera', 'focus', 'ortho_scale', 'production_lighting', 'preview_fps'))
    frames = []
    for f in receipts[2]['frames']:
        panel = Image.new('RGB', (640, 364), (35, 35, 35))
        draw = ImageDraw.Draw(panel)
        draw.text((8, 3), f'Vanguard attentive idle R115 / {view} / {f}', font=font, fill='white')
        for i, count in enumerate((2, 1)):
            im = Image.open(Path(receipts[count]['render_root']) / f'p{f:03d}.png').convert('RGBA').resize((320, 320), Image.Resampling.LANCZOS)
            panel.paste(im, (320 * i, 44), im.getchannel('A'))
            draw.text((320 * i + 8, 24), f'{count} javelin' + ('s' if count == 2 else '') + ' remaining', font=font, fill='white')
        frames.append(panel)
    assert len(frames) == 78
    atlas = Image.new('RGB', (640 * 8, 364 * math.ceil(len(frames) / 8)), (35, 35, 35))
    for i, im in enumerate(frames):
        atlas.paste(im, (i % 8 * 640, i // 8 * 364))
    palette = atlas.quantize(colors=256, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
    qs = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in frames]
    fps = receipts[2]['preview_fps']
    duration = [round((i + 1) * 100 / fps) * 10 - round(i * 100 / fps) * 10 for i in range(len(frames))]
    assert sum(duration) == 6500
    dest = root / f'vanguard_attentive_counts_{view}_r115.gif'
    assert not dest.exists()
    qs[0].save(dest, save_all=True, append_images=qs[1:], duration=duration, loop=0, disposal=2, optimize=False, palette=palette.getpalette())
    gif = Image.open(dest)
    assert gif.n_frames == len(frames) and dest.stat().st_size < 5_000_000
    for i, q in enumerate(qs):
        gif.seek(i)
        assert gif.info['duration'] == duration[i]
        assert ImageChops.difference(q.convert('RGB'), gif.convert('RGB')).getbbox() is None
    for band in range(math.ceil(len(frames) / 20)):
        sheet = Image.new('RGB', (1280, 910), (35, 35, 35))
        for i, im in enumerate(frames[band * 20:(band + 1) * 20]):
            sheet.paste(im.resize((320, 182)), (i % 4 * 320, i // 4 * 182))
        sheet.save(root / f'all_phases_{view}_{band + 1}.jpg', quality=96)
    print(view, '78 decoded matched-count frames;6500ms;', dest.stat().st_size, 'bytes', flush=True)
