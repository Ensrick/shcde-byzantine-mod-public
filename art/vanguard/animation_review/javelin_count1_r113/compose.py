"""Label complete clips; independently check every decoded GIF frame."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops

HERE = Path(__file__).resolve().parent
m = json.loads((HERE / 'manifest.json').read_text())
checks = json.loads((HERE / 'saved_checks.json').read_text())
assert checks['gates_passed'] and checks['sha256'] == m['sha256']
root = Path(m['raw_render_root']) / 'review'
root.mkdir(parents=True, exist_ok=True)
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 17)
for view in sys.argv[1:]:
    receipt = json.loads((HERE / f'{view}_receipt.json').read_text())
    assert receipt['scene_sha256'] == m['sha256']
    frames = []
    for f in receipt['frames']:
        im = Image.open(Path(receipt['render_root']) / f'p{f:03d}.png').convert('RGBA')
        panel = Image.new('RGB', (512, 544), (35, 35, 35))
        panel.paste(im, (0, 32), im.getchannel('A'))
        ImageDraw.Draw(panel).text((8, 5), f'Vanguard last-javelin throw R113 / {view} / {f}', font=font, fill='white')
        frames.append(panel)
    assert len(frames) == 50
    atlas = Image.new('RGB', (5120, 2720))
    for i, im in enumerate(frames):
        atlas.paste(im, (i % 10 * 512, i // 10 * 544))
    palette = atlas.quantize(colors=256, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
    qs = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in frames]
    dest = root / f'vanguard_javelin1_throw_{view}_r113.gif'
    qs[0].save(dest, save_all=True, append_images=qs[1:], duration=[50] * 50, loop=0, disposal=2, optimize=False, palette=palette.getpalette())
    gif = Image.open(dest)
    assert gif.n_frames == 50
    for i, q in enumerate(qs):
        gif.seek(i)
        assert gif.info['duration'] == 50
        assert ImageChops.difference(q.convert('RGB'), gif.convert('RGB')).getbbox() is None
    for band in range(2):
        sheet = Image.new('RGB', (1280, 1360), (35, 35, 35))
        for i, im in enumerate(frames[band * 25:(band + 1) * 25]):
            sheet.paste(im.resize((256, 272)), (i % 5 * 256, i // 5 * 272))
        sheet.save(root / f'all_phases_{view}_{band + 1}.jpg', quality=95)
    print(view, 'all50 frames decoded, 2500ms', flush=True)
