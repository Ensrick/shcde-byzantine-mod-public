"""Package completed native views without reading an unfinished frame folder."""
from PIL import Image, ImageDraw
from common import *
p = read('manifest.json')
assert sha(O / p['candidate']) == p['candidate_sha256']
records = read('media_receipt.json') if (O / 'media_receipt.json').exists() else {}
for name, source in read('render_receipt.json').items():
    if name in records:
        continue
    assert source['candidate_sha256'] == p['candidate_sha256']
    files = sorted((O / 'frames' / name).glob('*.png'))
    assert len(files) == 163
    dest = O / 'video_inputs' / name
    dest.mkdir(parents=True, exist_ok=False)
    margins = []
    for f in files:
        assert sha(f) == source['frames'][f.name]
        im = Image.open(f).convert('RGBA')
        assert im.size == (320, 320)
        bbox = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
        assert bbox is not None
        margins.append(min(bbox[0], bbox[1], 320 - bbox[2], 320 - bbox[3]))
        bg = Image.new('RGB', im.size, (25, 27, 31))
        bg.paste(im, mask=im.getchannel('A'))
        bg.save(dest / f.name)
    assert min(margins) >= 2, (name, min(margins))
    banks = []
    for start in range(0, 163, 24):
        canvas = Image.new('RGB', (1920, 1360), (25, 27, 31))
        draw = ImageDraw.Draw(canvas)
        for j, f in enumerate(files[start:start + 24]):
            xx, yy = j % 6 * 320, j // 6 * 340
            canvas.paste(Image.open(dest / f.name), (xx, yy + 20))
            draw.text((xx + 3, yy + 3), 'arrow/' + name + ' frame' + f.stem + '/162', fill='white')
        target = O / f'{name}_bank_{start // 24 + 1:02}.jpg'
        canvas.save(target, quality=94)
        banks.append({'file': target.name, 'sha256': sha(target), 'frames': [start, min(start + 23, 162)]})
    records[name] = {'candidate_sha256': p['candidate_sha256'], 'banks': banks,
                     'minimum_alpha_margin_px': min(margins), 'alpha_checked_frames': 163,
                     'video_inputs': {f.name: sha(f) for f in sorted(dest.glob('*.png'))}}
write('media_receipt.json', records)
print('ARROW_NATIVE_BANKS_READY', list(records))
