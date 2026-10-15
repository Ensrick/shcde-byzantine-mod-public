"""Finish a changed layer against verified base geometry; preserve atlas layout.

No image is hand-masked or recolored. Coats inherit unchanged 3D team IDs;
shield masks come from each actual variant's new 3D emission pass.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

import numpy as np
from PIL import Image

O = Path(__file__).resolve().parent
S = O.parent / 'r164'
sys.path.insert(0, str(S))
from export_support import shadow_coverage


def sha(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def rgba(path):
    with Image.open(path) as image:
        return image.convert('RGBA')


def finish(family, key, action):
    layer = 'lower' if family == 'coat' else 'upper'
    rawdir = O / '_work/raw' / family / key / action
    base = S / '_work/raw' / action
    basefinished = S / '_work/finished' / action
    raw = json.loads((rawdir / 'frames.json').read_bytes())
    bf = json.loads((basefinished / 'frames.json').read_bytes())
    spec = next(x for x in json.loads((O / 'plan.json').read_bytes())['actions'] if x['id'] == action)
    assert raw['complete'] and raw['variant_family'] == family and raw['variant_key'] == key
    assert raw['base_receipt_sha256'] == sha(base / 'frames.json')
    assert raw['variant_renderer_sha256'] == sha(O / 'render.py')
    assert raw['material_adapter_sha256'] == sha(O / 'materials.py')
    assert raw['camera'] == bf['camera'] and raw['input_sha256'] == spec['candidate_sha256']
    expected = {(i, f) for i in range(spec['samples']) for f in spec['facings']}
    assert {(r['phase_index'], r['horse_facing']) for r in raw['frames']} == expected
    base_records = {r['key']: r for r in bf['frames']}
    cfg = json.loads((S / 'inputs.json').read_bytes())['config']
    width, height = bf['camera']['canvas']
    py = bf['camera']['pivot_px_top_left'][1]
    green = np.broadcast_to(np.clip(np.rint(cfg['mask']['green_intercept'] + cfg['mask']['green_slope_per_px'] * (np.arange(height)[:, None] - py)), 0, 255).astype('uint8'), (height, width))
    dest = O / '_work/finished' / family / key / action
    assert not dest.exists() or not any(dest.iterdir()), 'Unreceipted finish must be preserved'
    dest.mkdir(parents=True, exist_ok=True)
    records = []
    changed_rgb_pixels = 0
    for frame in raw['frames']:
        original = base_records[frame['key']]
        path = rawdir / frame['images'][layer]['path']
        assert sha(path) == frame['images'][layer]['sha256']
        image = rgba(path)
        alpha = image.getchannel('A')
        base_image = rgba(base / (frame['key'] + '_' + layer + '.png'))
        assert alpha.tobytes() == base_image.getchannel('A').tobytes(), ('Variant changed projected geometry/alpha', family, key, action, frame['key'])
        if family == 'coat':
            with np.load(base / frame['shadow_geometry']) as geometry:
                coverage = shadow_coverage(geometry['points'], geometry['triangles'], (width, height), cfg['shadow']['supersample'])
            shadow = Image.new('RGBA', (width, height))
            shadow.putalpha(coverage.point(lambda v: round(v * cfg['shadow']['alpha'] / 255)))
            image = Image.alpha_composite(shadow, image)
            mask = rgba(basefinished / original['images'][layer]['mask'])
        else:
            idpath = rawdir / frame['images']['upper_id']['path']
            assert sha(idpath) == frame['images']['upper_id']['sha256']
            ids = rgba(idpath)
            values = np.zeros((height, width, 4), dtype='uint8')
            values[:, :, 0] = np.asarray(ids.getchannel('R'))
            values[:, :, 1] = green
            values[:, :, 3] = np.asarray(alpha)
            values[np.asarray(alpha) == 0] = 0
            mask = Image.fromarray(values)
        assert image.getchannel('A').tobytes() == mask.getchannel('A').tobytes()
        old_finished = rgba(basefinished / original['images'][layer]['path'])
        assert image.getchannel('A').tobytes() == old_finished.getchannel('A').tobytes()
        changed_rgb_pixels += int(np.any(np.asarray(image)[:, :, :3] != np.asarray(old_finished)[:, :, :3], axis=2).sum())
        assert list(image.getbbox()) == original['images'][layer]['bounds']
        name = frame['key'] + '_' + layer
        image.save(dest / (name + '.png'))
        mask.save(dest / (name + '_m.png'))
        records.append(dict(key=frame['key'], phase=frame['phase_index'], facing=frame['horse_facing'],
                            image=name + '.png', mask=name + '_m.png', image_sha256=sha(dest / (name + '.png')),
                            mask_sha256=sha(dest / (name + '_m.png')), bounds=original['images'][layer]['bounds']))
    result = dict(complete=True, family=family, variant=key, action=action, layer=layer,
                  count=len(records), raw_sha256=sha(rawdir / 'frames.json'), base_finished_sha256=sha(basefinished / 'frames.json'),
                  recipe_sha256=sha(Path(__file__)), original_alpha_and_bounds_exact=True,
                  geometry_and_shadow_reused_from_same_verified_source=True, frames=records)
    assert changed_rgb_pixels > 0, ('Variant produced no visual change', family, key, action)
    result['changed_rgb_pixels'] = changed_rgb_pixels
    (dest / 'frames.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    return result, dest


def pack(family, key, action, finished, src):
    layer = finished['layer']
    base = S / '_work/atlas' / action / layer
    baseline = json.loads((base / 'manifest.json').read_bytes())
    assert baseline['frame_count'] == finished['count']
    byslot = {r['phase'] * 8 + r['facing']: r for r in finished['frames']}
    dest = O / '_work/atlas' / family / key / action / layer
    dest.mkdir(parents=True, exist_ok=False)
    pages = []
    for page_index, page in enumerate(baseline['pages']):
        beauty = Image.new('RGBA', tuple(page['size']))
        mask = Image.new('RGBA', tuple(page['size']))
        records = [r for r in baseline['frames'] if r['page'] == page_index]
        for frame in records:
            selected = byslot[frame['slot']]
            assert selected['bounds'] == frame['box']
            for prop, canvas in [('image', beauty), ('mask', mask)]:
                p = src / selected[prop]
                assert sha(p) == selected[prop + '_sha256']
                canvas.paste(rgba(p).crop(frame['box']), (frame['x'], frame['y']))
        png, mpng = dest / page['file'], dest / page['mask']
        beauty.save(png, compress_level=4)
        mask.save(mpng, compress_level=4)
        old_alpha = rgba(base / page['file']).getchannel('A').tobytes()
        assert beauty.getchannel('A').tobytes() == mask.getchannel('A').tobytes() == old_alpha
        saved_beauty, saved_mask = rgba(png), rgba(mpng)
        for frame in records:
            selected = byslot[frame['slot']]
            rect = (frame['x'], frame['y'], frame['x'] + frame['w'], frame['y'] + frame['h'])
            for prop, saved in [('image', saved_beauty), ('mask', saved_mask)]:
                assert saved.crop(rect).tobytes() == rgba(src / selected[prop]).crop(frame['box']).tobytes()
        pages.append(dict(file=png.name, mask=mpng.name, size=page['size'], sha256=sha(png), mask_sha256=sha(mpng)))
    shutil.copyfile(base / 'frames.tsv', dest / 'frames.tsv')
    result = dict(complete=True, family=family, variant=key, action=action, layer=layer,
                  frame_count=finished['count'], pages=pages, frames=baseline['frames'],
                  input_frames_sha256=sha(src / 'frames.json'), frames_tsv_sha256=sha(dest / 'frames.tsv'),
                  base_frames_tsv_sha256=sha(base / 'frames.tsv'), recipe_sha256=sha(Path(__file__)),
                  all_pivots_and_rectangles_exact=True, every_color_and_mask_crop_roundtripped=True,
                  changed_rgb_pixels=finished['changed_rgb_pixels'],
                  installed=False)
    (dest / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print('VERIFIED VARIANT LAYER', family, key, action, finished['count'], 'frames', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('family', choices=['coat', 'shield'])
    parser.add_argument('key')
    parser.add_argument('action')
    args = parser.parse_args()
    result, folder = finish(args.family, args.key, args.action)
    pack(args.family, args.key, args.action, result, folder)
