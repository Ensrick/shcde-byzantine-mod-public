"""Compose the current four native outfit-review frames, without painting them."""
from pathlib import Path
import hashlib
import json
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
S = json.loads((H / 'scene_receipt.json').read_text(encoding='utf-8'))
R = json.loads((H / 'render_scene_receipt.json').read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert R['scene_sha256'] == S['scene_sha256'] == sha(S['scene'])
assert len(R['rows']) == 4
rows = {r['view']: r for r in R['rows']}
assert set(rows) == {1, 'rider_0', 'rider_2', 'rider_4'}
for r in rows.values():
    assert sha(r['file']) == r['sha256']
    box = Image.open(r['file']).getchannel('A').getbbox()
    assert box and box[0] > 0 and box[1] > 0
    im = Image.open(r['file'])
    assert box[2] < im.width and box[3] < im.height, ('cropped model', r['view'], box)

font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 20)
small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 16)
bg = (235, 231, 221)
outputs = []

def put(canvas, path, box):
    im = Image.open(path).convert('RGBA')
    im.thumbnail((box[2], box[3]), Image.Resampling.LANCZOS)
    canvas.paste(im, (box[0] + (box[2] - im.width) // 2,
                      box[1] + (box[3] - im.height) // 2), im)

def save(im, name):
    p = H / name
    im.save(p, quality=94)
    outputs.append(p)

im = Image.new('RGB', (640, 690), bg)
ImageDraw.Draw(im).text((18, 14), 'Complete Nordwar outfit — mounted quarter', font=font, fill='#24211d')
put(im, rows[1]['file'], (0, 45, 640, 640))
save(im, 'full_scale_mounted.jpg')

im = Image.new('RGB', (1440, 660), bg)
d = ImageDraw.Draw(im)
for j, (k, label) in enumerate([(0, 'front'), (2, 'side'), (4, 'back')]):
    d.text((j * 480 + 14, 14), 'Rider ' + label + ' — horse hidden', font=small, fill='#24211d')
    put(im, rows['rider_' + str(k)]['file'], (j * 480, 45, 480, 600))
save(im, 'full_scale_rider_three_views.jpg')

for k, label in [(0, 'front'), (2, 'side'), (4, 'back')]:
    im = Image.new('RGB', (640, 850), bg)
    ImageDraw.Draw(im).text((18, 14), 'Complete Nordwar outfit — rider ' + label, font=font, fill='#24211d')
    put(im, rows['rider_' + str(k)]['file'], (0, 45, 640, 800))
    save(im, f'full_scale_rider_{label}.jpg')

original = json.loads((H.parent / 'design_r86/render_final_scene_receipt.json').read_text(encoding='utf-8'))['rows'][8]
assert sha(original['file']) == original['sha256']
im = Image.new('RGB', (1280, 850), bg)
d = ImageDraw.Draw(im)
for j, path, label in [(0, original['file'], 'Rejected R86 — reversed/partial outfit'),
                       (1, rows['rider_0']['file'], 'R87b — full set, neck restored')]:
    d.text((j * 640 + 15, 14), label, font=small, fill='#24211d')
    put(im, path, (j * 640, 45, 640, 800))
save(im, 'before_after_front.jpg')

# The former 12-frame review belongs to the rejected skin-collar trial.
# Keep its already frozen copies, and remove only these stale root duplicates.
for name in ['full_scale_rider_four_views.jpg', 'full_scale_eight_facings.jpg']:
    p = H / name
    if p.exists():
        frozen = H / 'failed_neck_collar' / name
        assert frozen.exists() and sha(p) == sha(frozen)
        p.unlink()

(H / 'media_receipt.json').write_text(json.dumps(dict(
    scene_sha256=S['scene_sha256'], native_frames=4,
    outputs=[dict(file=str(p), sha256=sha(p)) for p in outputs],
    operations='Four unpainted native Cycles frames: mounted quarter and rider front/side/back. Horse/tack hidden in memory only for labeled inspection. No raster team-color edits.',
    author_review='pending', installed=False), indent=2), encoding='utf-8')
print('R87b current four-frame native outfit review composed', len(outputs))
