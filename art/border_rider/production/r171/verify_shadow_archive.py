"""Verify every archived shadow with original sprites and atlas crops."""
import argparse
from hashlib import sha256
import importlib.util
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile

from coat_finish import BASE, HERE, VARIANTS, SharedShadow, hash_file, pack_coat, read_rgba


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('moving_aim_1',))
    parser.add_argument('sha256')
    parser.add_argument('--pack-fixture', action='store_true')
    parser.add_argument('--compare-legacy', action='store_true')
    args = parser.parse_args()
    if args.compare_legacy and not args.pack_fixture:
        parser.error('Legacy comparison requires the complete pack fixture')
    root = BASE / '_work'
    raw, fin, atl = (root / p / args.action for p in ('raw', 'finished', 'atlas'))
    dest = HERE / '_work' / (args.action + '-shadow.zip')
    if hash_file(dest) != args.sha256:
        raise ValueError('Shadow archive differs from the completed producer output')
    data = (raw / 'frames.json').read_bytes()
    rows = {r['key']: r for r in json.loads(data)['frames']}
    finished_data = (fin / 'frames.json').read_bytes()
    finished = {r['key']: r for r in json.loads(finished_data)['frames']}
    src = atl / 'lower'
    layout = json.loads((src / 'manifest.json').read_bytes())
    assert layout['input_frames_sha256'] == sha256(finished_data).hexdigest()
    config = json.loads((BASE / 'inputs.json').read_bytes())['config']['shadow']
    began = perf_counter()
    frames = 0
    with ZipFile(dest) as archive:
        shared = SharedShadow(archive, data, config)
        for i, page in enumerate(layout['pages']):
            atlas = read_rgba(src, page['file'], page['sha256'], tuple(page['size']))
            masks = read_rgba(src, page['mask'], page['mask_sha256'], tuple(page['size']))
            for frame in layout['frames']:
                if frame['page'] != i:
                    continue
                phase, facing = divmod(frame['slot'], 8)
                key = f'{phase:03d}_{facing}'
                original = rows[key]['images']['lower']
                base = finished[key]['images']['lower']
                rgba = read_rgba(raw, original['path'], original['sha256'], shared.size)
                old = read_rgba(fin, base['path'], base['sha256'], shared.size)
                mask = read_rgba(fin, base['mask'], base['mask_sha256'], shared.size)
                merged = shared.composite(key, rgba, old.getchannel('A').tobytes(), mask.getchannel('A').tobytes())
                assert merged.tobytes() == old.tobytes(), key
                assert merged.getbbox() == tuple(frame['box']) == tuple(base['bounds']), key
                x, y, w, h = (frame[n] for n in ('x', 'y', 'w', 'h'))
                assert atlas.crop((x, y, x + w, y + h)).tobytes() == merged.crop(frame['box']).tobytes(), key
                assert masks.crop((x, y, x + w, y + h)).tobytes() == mask.crop(frame['box']).tobytes(), key
                frames += 1
    assert frames == len(rows) == len(finished) == 512
    fixture = None
    if args.pack_fixture:
        fixture = check_pack_fixture(args.action, raw, fin, src, dest, args.sha256, args.compare_legacy)
    print(json.dumps(dict(action=args.action, frames=frames, lower_sprite_rgba_exact=True,
                          atlas_color_and_mask_crops_exact=frames * 2,
                          shadow_archive_bytes=dest.stat().st_size, shadow_archive_sha256=args.sha256,
                          seconds=perf_counter() - began, new_variant_colors_rendered=False,
                          synthetic_pack_fixture=fixture), indent=2))


def check_pack_fixture(action, raw, fin, src, shadow, shadow_hash, compare_legacy):
    """Use original frames and one deliberate changed pixel to drive real packing."""
    started = perf_counter()
    data = (raw / 'frames.json').read_bytes()
    fake = json.loads(data)
    fake.update(variant_family='coat', variant_key='fixture', changed_layer='lower',
                base_receipt_sha256=sha256(data).hexdigest(),
                variant_renderer_sha256=hash_file(VARIANTS / 'render.py'),
                material_adapter_sha256=hash_file(VARIANTS / 'materials.py'))
    with TemporaryDirectory(prefix='coat-pack-fixture-', dir=HERE / '_work') as temporary:
        directory = Path(temporary).resolve()
        variant = directory / '_work/raw/coat/fixture' / action
        variant.mkdir(parents=True)
        for index, frame in enumerate(fake['frames']):
            row = frame['images']['lower']
            existing = raw / row['path']
            if index:
                # Tests compare the full published atlas using existing pixels.
                # Link to the read-only inputs without duplicating the corpus.
                (variant / row['path']).hardlink_to(existing)
                continue
            image = read_rgba(raw, row['path'], row['sha256'], (384, 384))
            point = next((i % 384, i // 384) for i, a in enumerate(image.getchannel('A').tobytes()) if a == 255)
            r, g, b, alpha = image.getpixel(point)
            image.putpixel(point, (r ^ 0xff, g, b, alpha))
            buffer = BytesIO()
            image.save(buffer, format='PNG')
            value = buffer.getvalue()
            (variant / row['path']).write_bytes(value)
            row['sha256'] = sha256(value).hexdigest()
        (variant / 'frames.json').write_text(json.dumps(fake), encoding='utf8')
        output = directory / 'atlas'
        before_pack = perf_counter()
        receipt = pack_coat(action, 'fixture', raw, fin, src, variant, shadow, shadow_hash, output)
        pack_seconds = perf_counter() - before_pack
        assert receipt['changed_rgb_pixels'] == 1 and receipt['frames'] == 512
        assert (output / 'frames.tsv').read_bytes() == (src / 'frames.tsv').read_bytes()
        assert all(hash_file(output / row['mask']) == row['mask_sha256'] for row in receipt['pages'])
        assert not receipt['ready_for_install']
        result = dict(frames=receipt['frames'], changed_fixture_pixels=1, source_table_exact=True,
                      shared_mask_pages_byte_exact=True, pack_seconds=pack_seconds,
                      fixture_and_pack_seconds=perf_counter() - started)
        if compare_legacy:
            result.update(compare_legacy_output(directory, output, action, receipt, pack_seconds))
        return result


def compare_legacy_output(directory, output, action, optimized, pack_seconds):
    # Exercise the original production functions against the identical fixture.
    # Only this module instance's output directory changes. Frozen recipe files
    # and historical producer outputs are never opened for writing.
    path = VARIANTS / 'finish_pack.py'
    spec = importlib.util.spec_from_file_location('original_r166_finish_pack', path)
    legacy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(legacy)
    legacy.O = directory
    for name in ('render.py', 'materials.py', 'plan.json'):
        (directory / name).hardlink_to(VARIANTS / name)
    started = perf_counter()
    receipt, finished = legacy.finish('coat', 'fixture', action)
    legacy.pack('coat', 'fixture', action, receipt, finished)
    elapsed = perf_counter() - started
    original = directory / '_work/atlas/coat/fixture' / action / 'lower'
    assert (original / 'frames.tsv').read_bytes() == (output / 'frames.tsv').read_bytes()
    page_images = 0
    for row in optimized['pages']:
        for prop in ('file', 'mask'):
            name = row[prop]
            # Original mask PNG encoding may differ even if every RGBA pixel
            # matches the base mask page already used as the new output.
            from PIL import Image
            with Image.open(original / name) as a, Image.open(output / name) as b:
                assert a.size == b.size and a.tobytes() == b.tobytes(), name
            page_images += 1
    return dict(legacy_finish_pack_seconds=elapsed, new_finish_pack_speedup=elapsed / pack_seconds,
                identical_atlas_page_images=page_images, legacy_frame_table_byte_exact=True)


if __name__ == '__main__':
    main()
