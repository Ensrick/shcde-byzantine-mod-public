import json
from pathlib import Path
from PIL import Image, ImageDraw
O = Path(__file__).resolve().parent
for ident in ('standing_aim_3', 'standing_aim_4'):
    m = json.loads((O / ('native_proof_' + ident + '_B.json')).read_bytes())
    for kind, (w, h) in {'full': (320, 520), 'close': (400, 540)}.items():
        out = Image.new('RGB', (w * 3, (h + 28) * 5), (165, 165, 165))
        d = ImageDraw.Draw(out)
        for j, f in enumerate((691, 721, 751, 781, 810)):
            for i, view in enumerate(('right', 'rear', 'front_quarter')):
                row = next(r for r in m['frames'] if r['frame'] == f and r['view'] == view and r['kind'] == kind)
                im = Image.open(O / row['file']).convert('RGBA')
                out.paste(im, (i * w, j * (h + 28) + 28), im)
                d.text((i * w + 8, j * (h + 28) + 8), ident + ' ' + view + ' f' + str(f), fill=(8, 8, 8))
        out.save(O / (ident + '_proof_' + kind + '_B.jpg'), quality=96)
print('Five phases, all three views, no missing source poses.')
