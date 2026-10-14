"""Finish and inspectable sheets for the complete approved rest export."""
from pathlib import Path
from types import SimpleNamespace
import ctypes, hashlib, json, os, sys
import numpy as np
from PIL import Image, ImageDraw

if os.name == 'nt':
    kernel = ctypes.windll.kernel32
    process = kernel.GetCurrentProcess()
    assert kernel.SetProcessAffinityMask(process, (1 << 15) if os.cpu_count() >= 16 else 1)
H = Path(__file__).resolve().parent; R = H.parents[3]; W = H / '_work'
sys.path.insert(0, str(R / 'art/hoplite/sprites'))
import finish_sprites as fs
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rec = read(H / 'rest_render_receipt.json'); raw = (R / rec['raw_manifest']).parent
assert sha(raw / 'frames.json') == rec['manifest_sha256']
man = read(raw / 'frames.json'); assert len(man['frames']) == 576
assert not (H / 'rest_finish_receipt.json').exists()
for row in man['frames']:
    for field, digest in [('image', 'beauty_sha256'), ('raw_mask', 'mask_sha256')]:
        assert sha(raw / row[field]) == row[digest]
clipped = fs.finish_group(SimpleNamespace(raw=raw.parent, out=W / 'finished', body_finish=False), 'rest')
assert not clipped, clipped
out = W / 'finished/rest'; finished = read(out / 'frames.json'); frames = finished['frames']
assert all(x['team_on_shadow_only'] == 0 and x['shadow_only_pixels'] > 0 for x in frames)
assert max(x['raw_mask_alpha_max_diff'] for x in frames) <= 1
boxes = [Image.open(out / f['image']).getchannel('A').getbbox() for f in frames]
crop = (min(b[0] for b in boxes) - 4, min(b[1] for b in boxes) - 4,
        max(b[2] for b in boxes) + 4, max(b[3] for b in boxes) + 4)
assert crop[0] >= 0 and crop[1] >= 0 and crop[2] <= 384 and crop[3] <= 384
cw, ch = crop[2] - crop[0], crop[3] - crop[1]
palette = (.8, .109, .219)
lookup = {(f['phase'], f['facing']): f for f in frames}

def image(f):
    im = Image.open(out / f['image']).convert('RGBA').crop(crop)
    mask = np.asarray(Image.open(out / f['mask']).convert('RGBA').crop(crop))[:, :, :1].astype(float) / 255
    px = np.asarray(im).copy(); rgb = px[:, :, :3].astype(float)
    rgb *= 1 - mask + mask * np.array(palette)[None, None, :]
    px[:, :, :3] = np.rint(np.clip(rgb, 0, 255)).astype('uint8')
    return Image.fromarray(px)

names = ['right-back', 'right', 'right-front', 'front', 'left-front', 'left', 'left-back', 'back']
sheets = []
for start in range(0, 72, 8):
    count = min(8, 72 - start)
    page = Image.new('RGB', (cw * 8, (ch + 20) * count), (52, 53, 57)); draw = ImageDraw.Draw(page)
    for row, phase in enumerate(range(start, start + count)):
        for facing in range(8):
            im = image(lookup[phase, facing]); x, y = facing * cw, row * (ch + 20)
            page.paste(im, (x, y + 20), im); draw.text((x + 3, y + 3), f'{phase * .05:.2f}s {names[facing]}', fill='white')
    p = H / f'rest_phases_{start:02d}.jpg'; page.save(p, quality=93)
    sheets.append({'path': p.relative_to(R).as_posix(), 'sha256': sha(p), 'phases': [start, start + count - 1]})
proof = Image.new('RGB', (cw * 4, (ch + 20) * 2), (52, 53, 57)); draw = ImageDraw.Draw(proof)
for facing in range(8):
    im = image(lookup[0, facing]); x, y = (facing % 4) * cw, (facing // 4) * (ch + 20)
    proof.paste(im, (x, y + 20), im); draw.text((x + 3, y + 3), names[facing], fill='white')
proof.save(H / 'rest_all_facings.png')
record = {'status': 'FINISHED complete rest action; actual visual sheet inspection pending',
          'raw_manifest_sha256': rec['manifest_sha256'], 'frames': 576, 'phases': 72, 'facings': 8,
          'duration_seconds': 3.6, 'sample_fps': 20, 'review_only_fixed_crop': crop,
          'body_finish': False, 'outline': False, '3D_team_mask': True,
          'minimum_shadow_only_pixels': min(x['shadow_only_pixels'] for x in frames),
          'team_on_shadow_only': 0, 'maximum_raw_mask_alpha_difference': max(x['raw_mask_alpha_max_diff'] for x in frames),
          'sheets': sheets,
          'finished_manifest': (out / 'frames.json').relative_to(R).as_posix(),
          'finished_manifest_sha256': sha(out / 'frames.json'),
          'scope': 'Current approved scale/steel normal-team rest bank only. All actions/loadouts/routing/install remain separate; no game write.'}
(H / 'rest_finish_receipt.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf8')
print('## R115 finished', len(frames), 'rest sprites;', len(sheets), 'complete chronological review pages', flush=True)
