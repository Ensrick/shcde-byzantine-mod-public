"""Layout native pixels; no repainting, generated art or geometry alteration."""
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
O = Path(__file__).resolve().parent
variant = sys.argv[1] if len(sys.argv) > 1 else 'B'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
for ident, label in (('standing_aim_3', 'Far-right shot'), ('standing_aim_4', 'Rear shot')):
    if len(sys.argv)>2 and ident != sys.argv[2]:
        continue
    manifest = json.loads((O / ('native_render_' + ident + '_' + variant + '.json')).read_bytes())
    for kind, (w, h) in {'full': (320, 520), 'close': (400, 540)}.items():
        frames = []
        for f in range(691, 811, 3):
            out = Image.new('RGB', (w * 3, h + 36), (165, 165, 165))
            draw = ImageDraw.Draw(out)
            for i, view in enumerate(('right', 'rear', 'front_quarter')):
                row = next(r for r in manifest['frames'] if r['frame'] == f and r['view'] == view and r['kind'] == kind)
                p = O / row['file']
                assert sha(p) == row['sha256']
                im = Image.open(p).convert('RGBA')
                assert im.size == (w, h)
                out.paste(im, (i * w, 36), im)
                draw.text((i * w + 8, 8), label + ' | ' + view.replace('_', ' ') + ' | ' + format((f - 691) / 30, '.1f') + 's', fill=(8, 8, 8))
            frames.append(out)
        dest = O / (ident + '_' + kind + '_' + variant + '.gif')
        assert not dest.exists()
        frames[0].save(dest, save_all=True, append_images=frames[1:], duration=100, loop=0, disposal=2, optimize=False)
        gif = Image.open(dest)
        assert gif.n_frames == 40
        for i, view in enumerate(('right', 'rear', 'front_quarter')):
            sheet = Image.new('RGB', (1600, 1080), (165, 165, 165))
            draw = ImageDraw.Draw(sheet)
            for n in range(40):
                gif.seek(n)
                im = gif.convert('RGB').crop((i * w, 36, (i + 1) * w, h + 36))
                im = ImageOps.contain(im, (160, 235), Image.Resampling.LANCZOS)
                x = n % 10 * 160
                y = n // 10 * 270
                sheet.paste(im, (x + (160 - im.width) // 2, y + 25))
                draw.text((x + 4, y + 5), str(n) + ' | ' + format(n / 10, '.1f') + 's', fill=(8, 8, 8))
            sheet.save(O / (ident + '_' + view + '_' + kind + '_decoded_' + variant + '.jpg'), quality=96)
        if kind == 'close':
            phase = Image.new('RGB', (w * 3, (h + 36) * 4), (165, 165, 165))
            for i, n in enumerate((0, 10, 20, 35)):
                phase.paste(frames[n], (0, (h + 36) * i))
            phase.save(O / (ident + '_close_phases_' + variant + '.jpg'), quality=96)
        print('Composed', dest.name, '40 complete draw/release/recovery frames.')
