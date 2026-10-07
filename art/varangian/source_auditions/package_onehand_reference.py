"""Compose a phone-size original-source GIF and all decoded review frames."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw

parser = argparse.ArgumentParser()
parser.add_argument('--round', type=Path, required=True)
args = parser.parse_args()
folder = args.round.absolute()
out = folder / 'render'
receipt = json.loads((out / 'receipt.json').read_text())
preparation = json.loads((folder / 'prepared/preparation.json').read_text())
assert receipt['status'] == 'complete' and receipt['source_unchanged']
assert receipt['source_sha256'] == preparation['scene_sha256']
assert len(receipt['actions']) == 1
action = receipt['actions'][0]
assert action['name'] == preparation['original_action']
timing = action['gif_frame_durations_ms']
samples = action['samples']
assert len(timing) == len(samples)
frames = []
for sample in samples:
    pic = Image.open(out / sample['images']['quarter']).convert('RGBA')
    frame = Image.new('RGBA', (pic.width, pic.height + 24), (22, 25, 30, 255))
    frame.alpha_composite(pic, (0, 24))
    im = frame.convert('RGB')
    ImageDraw.Draw(im).text((8, 6), 'Original Knight - horizontal cut', fill='white')
    frames.append(im)
target = folder / 'knight_horizontal_source.gif'
assert not target.exists(), 'Keep prior encoded evidence'
frames[0].copy().save(target, save_all=True,
                     append_images=[x.copy() for x in frames[1:]],
                     duration=timing, loop=0, optimize=False, disposal=2)
gif = Image.open(target)
assert gif.n_frames == len(samples)
decoded = []
durations = []
for i in range(gif.n_frames):
    gif.seek(i)
    decoded.append(gif.convert('RGB').copy())
    durations.append(gif.info['duration'])
assert durations == timing


def sheet(images, labels, dest):
    w, h = images[0].size
    cols = 4
    page = Image.new('RGB', (w * cols, (h + 20) * ((len(images) + cols - 1) // cols)), (35, 38, 42))
    draw = ImageDraw.Draw(page)
    for i, (image, label) in enumerate(zip(images, labels)):
        x, y = (i % cols) * w, (i // cols) * (h + 20)
        page.paste(image, (x, y + 20))
        draw.text((x + 8, y + 5), label, fill='white')
    page.save(dest, quality=94)


labels = [f'frame {x["source_frame"]:.1f}' for x in samples]
sheet(decoded, labels, folder / 'quarter_decoded.jpg')
for view in receipt['views']:
    images = []
    for sample in samples:
        pic = Image.open(out / sample['images'][view]).convert('RGBA')
        bg = Image.new('RGBA', pic.size, (22, 25, 30, 255))
        bg.alpha_composite(pic)
        images.append(bg.convert('RGB'))
    sheet(images, labels, folder / f'all_frames_{view}.jpg')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
record = {'state': 'PROPOSED_REFERENCE_AUDITION', 'author_review': 'not_reviewed',
          'source_sha256': preparation['source_sha256'],
          'prepared_scene_sha256': preparation['scene_sha256'],
          'full_original_action': action['name'], 'encoded_frames': gif.n_frames,
          'gif_durations_ms': durations, 'gif_sha256': sha(target),
          'views': receipt['views'],
          'evidence': {p.name: sha(p) for p in folder.glob('*.jpg')},
          'scope': 'Original KayKit donor only; no Varangian retarget or source modification'}
(folder / 'audition.json').write_text(json.dumps(record, indent=2), encoding='utf8')
print('ORIGINAL_SOURCE_AUDITION_PACKAGED', gif.n_frames, target, flush=True)
