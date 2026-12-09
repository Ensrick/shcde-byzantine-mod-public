"""Finish a complete lower layer from verified renders, sharing the base shadow.

The shadow archive contains one lossless alpha plane per source frame. Coat
renders consume that same archive, including at partially covered coat pixels.
The output keeps the R166 mask and bounds contract. No sprites are recoloured.
"""
import argparse
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
from struct import pack, unpack
from time import perf_counter
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image

from shadow import coverage

HEADER = b'BRSH\x01'
HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'r164'
VARIANTS = HERE.parent / 'r166'


def digest(data):
    return sha256(data).hexdigest()


def hash_file(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def read_rgba(folder, name, expected, size):
    if Path(name).name != name:
        raise ValueError('Sprite path must be a single artifact name')
    data = (folder / name).read_bytes()
    if digest(data) != expected:
        raise ValueError('Sprite hash changed: ' + name)
    with Image.open(BytesIO(data)) as image:
        if image.size != size:
            raise ValueError('Unexpected sprite dimensions: ' + name)
        return image.convert('RGBA')


def build_shadow_archive(path, raw_folder, receipt_data, config):
    """Build once from the unchanged projected geometry, with no PNG tree."""
    receipt = json.loads(receipt_data)
    width, height = receipt['camera']['canvas']
    if (width, height) != (384, 384) or not receipt['complete'] or config['supersample'] != 3:
        raise ValueError('Expected a complete 384px Border Rider render receipt')
    keys = [row['key'] for row in receipt['frames']]
    phases, extra = divmod(len(keys), 8)
    if extra or keys != [f'{p:03d}_{f}' for p in range(phases) for f in range(8)] or not 1 <= phases <= 77:
        raise ValueError('Incomplete or duplicate shadow frame keys')
    metadata = dict(raw_receipt_sha256=digest(receipt_data), config=config,
                    canvas=[width, height], keys=keys)
    table = [round(value * config['alpha'] / 255) for value in range(256)]
    with ZipFile(path, 'x', compression=ZIP_DEFLATED, compresslevel=1) as archive:
        archive.writestr('manifest.json', json.dumps(metadata).encode())
        for row in receipt['frames']:
            key = row['key']
            if row['shadow_geometry'] != key + '.shadow.npz':
                raise ValueError('Unexpected projected geometry artifact name')
            with np.load(raw_folder / row['shadow_geometry'], allow_pickle=False) as mesh:
                source = coverage(mesh['points'], mesh['triangles'], (width, height), config['supersample'])
            shadow = source.point(table)
            archive.writestr(key, HEADER + pack('<HH', width, height) + shadow.tobytes())
    return dict(metadata, sha256=hash_file(path))


class SharedShadow:
    def __init__(self, archive, raw_receipt_data, config):
        self.source = archive
        self.metadata = json.loads(archive.read('manifest.json'))
        if self.metadata['raw_receipt_sha256'] != digest(raw_receipt_data) or self.metadata['config'] != config:
            raise ValueError('Shared shadow was made from a different source or recipe')
        names = self.metadata['keys']
        if len(set(names)) != len(names) or sorted(archive.namelist()) != sorted(['manifest.json', *names]):
            raise ValueError('Shadow archive membership changed')
        self.size = tuple(self.metadata['canvas'])
        if self.size != (384, 384):
            raise ValueError('Unexpected shared shadow canvas')

    def composite(self, key, image, expected_alpha, mask_alpha):
        width, height = self.size
        entry = self.source.getinfo(key)
        if entry.file_size != len(HEADER) + 4 + width * height:
            raise ValueError('Unexpected shared shadow extent')
        blob = self.source.read(entry)
        if blob[:len(HEADER)] != HEADER or unpack('<HH', blob[len(HEADER):len(HEADER)+4]) != self.size:
            raise ValueError('Invalid shared shadow header')
        shadow = Image.new('RGBA', self.size)
        shadow.putalpha(Image.frombytes('L', self.size, blob[len(HEADER)+4:]))
        merged = Image.alpha_composite(shadow, image)
        if merged.getchannel('A').tobytes() != expected_alpha or expected_alpha != mask_alpha:
            raise ValueError('Coat shadow does not match base and mask alpha: ' + key)
        return merged


def checked_frames(receipt, action, spec):
    expected = {f'{phase:03d}_{facing}' for phase in range(spec['samples']) for facing in spec['facings']}
    rows = {row['key']: row for row in receipt['frames']}
    if (not receipt['complete'] or receipt['action'] != action or receipt['input_sha256'] != spec['candidate_sha256']
            or len(receipt['frames']) != len(expected) or set(rows) != expected):
        raise ValueError('Action receipt does not cover every approved frame')
    for key, row in rows.items():
        if key != f"{row['phase_index']:03d}_{row['horse_facing']}":
            raise ValueError('Action frame key disagrees with phase or facing')
    return rows


def pack_coat(action, key, raw, finished, source, variant, shadow_path, expected_shadow_hash, output):
    """Stream complete native lower sprites into the original page rectangles."""
    if not output.is_relative_to((HERE / '_work').resolve()):
        raise ValueError('Coat candidate must stay inside the owned export work directory')
    if output.exists():
        raise FileExistsError('Use a fresh candidate directory')
    if hash_file(shadow_path) != expected_shadow_hash:
        raise ValueError('Unexpected shadow archive hash')
    inputs_data = (BASE / 'inputs.json').read_bytes()
    inputs = json.loads(inputs_data)
    spec = next(row for row in inputs['actions'] if row['id'] == action)
    raw_data = (raw / 'frames.json').read_bytes()
    base_data = (finished / 'frames.json').read_bytes()
    variant_data = (variant / 'frames.json').read_bytes()
    original = json.loads(raw_data)
    base = json.loads(base_data)
    coat = json.loads(variant_data)
    base_rows = checked_frames(base, action, spec)
    raw_rows = checked_frames(original, action, spec)
    coat_rows = checked_frames(coat, action, spec)
    if (base['raw_receipt_sha256'] != digest(raw_data) or coat['base_receipt_sha256'] != digest(raw_data)
            or any(row['inputs_sha256'] != digest(inputs_data) for row in (original, base, coat))
            or base['camera'] != original['camera'] or coat['camera'] != original['camera']
            or coat['variant_family'] != 'coat' or coat['variant_key'] != key or coat['changed_layer'] != 'lower'
            or coat['variant_renderer_sha256'] != hash_file(VARIANTS / 'render.py')
            or coat['material_adapter_sha256'] != hash_file(VARIANTS / 'materials.py')):
        raise ValueError('Coat does not bind the exact base and 3D variant recipe')

    layout_data = (source / 'manifest.json').read_bytes()
    layout = json.loads(layout_data)
    table = (source / 'frames.tsv').read_bytes()
    if (layout['layer'] != 'lower' or layout['action'] != action
            or layout['frame_count'] != len(base_rows) or layout['frames_tsv_sha256'] != digest(table)
            or layout['input_frames_sha256'] != digest(base_data)):
        raise ValueError('Atlas layout does not bind the exact finished base')
    slots = [row['slot'] for row in layout['frames']]
    if sorted(slots) != list(range(len(base_rows))):
        raise ValueError('Atlas layout has missing or duplicated slots')
    if not all(0 <= frame['page'] < len(layout['pages']) for frame in layout['frames']):
        raise ValueError('Atlas layout references a missing page')

    output.mkdir(parents=True, exist_ok=False)
    size = tuple(base['camera']['canvas'])
    changed_pixels = 0
    results = []
    with ZipFile(shadow_path) as archive:
        shared = SharedShadow(archive, raw_data, inputs['config']['shadow'])
        for index, plan in enumerate(layout['pages']):
            page_size = tuple(plan['size'])
            if len(page_size) != 2 or not all(0 < dim <= 4096 for dim in page_size):
                raise ValueError('Invalid original atlas size')
            if plan['file'] != f'page{index}.png' or plan['mask'] != f'page{index}_m.png':
                raise ValueError('Unexpected atlas page name')
            page = Image.new('RGBA', page_size)
            mask_page = read_rgba(source, plan['mask'], plan['mask_sha256'], page_size)
            expected_crops = []
            for frame in layout['frames']:
                if frame['page'] != index:
                    continue
                phase, facing = divmod(frame['slot'], 8)
                name = f'{phase:03d}_{facing}'
                raw_image = raw_rows[name]['images']['lower']
                base_image = base_rows[name]['images']['lower']
                coat_image = coat_rows[name]['images']['lower']
                image = read_rgba(variant, coat_image['path'], coat_image['sha256'], size)
                original_raw = read_rgba(raw, raw_image['path'], raw_image['sha256'], size)
                if image.getchannel('A').tobytes() != original_raw.getchannel('A').tobytes():
                    raise ValueError('Coat changed projected alpha: ' + name)
                reference = read_rgba(finished, base_image['path'], base_image['sha256'], size)
                mask = read_rgba(finished, base_image['mask'], base_image['mask_sha256'], size)
                merged = shared.composite(name, image, reference.getchannel('A').tobytes(), mask.getchannel('A').tobytes())
                box = tuple(frame['box'])
                if box != tuple(base_image['bounds']) or box != merged.getbbox():
                    raise ValueError('Coat changed sprite bounds: ' + name)
                x, y, w, h = (frame[p] for p in ('x', 'y', 'w', 'h'))
                rect = (x, y, x + w, y + h)
                if x < 0 or y < 0 or rect[2] > page_size[0] or rect[3] > page_size[1]:
                    raise ValueError('Coat atlas rectangle outside original page')
                crop = merged.crop(box)
                if crop.size != (w, h) or mask_page.crop(rect).tobytes() != mask.crop(box).tobytes():
                    raise ValueError('Original atlas mask and native frame disagree: ' + name)
                changed_pixels += int(np.any(np.asarray(crop)[:, :, :3] != np.asarray(reference.crop(box))[:, :, :3], axis=2).sum())
                page.paste(crop, (x, y))
                expected_crops.append((rect, digest(crop.tobytes())))

            path = output / plan['file']
            page.save(path, compress_level=4)
            data = (source / plan['mask']).read_bytes()
            if digest(data) != plan['mask_sha256']:
                raise ValueError('Original mask page changed while packing')
            (output / plan['mask']).write_bytes(data)
            with Image.open(path) as readback:
                if readback.getchannel('A').tobytes() != mask_page.getchannel('A').tobytes():
                    raise ValueError('Coat and base mask page alpha differ')
                for rect, expected in expected_crops:
                    if digest(readback.crop(rect).tobytes()) != expected:
                        raise ValueError('Coat atlas crop failed lossless readback')
            results.append(dict(plan, sha256=hash_file(path), verified_crops=len(expected_crops)))
    if changed_pixels == 0 or sum(p['verified_crops'] for p in results) != len(base_rows):
        raise ValueError('Identical coat or incomplete atlas is not a release candidate')
    (output / 'frames.tsv').write_bytes(table)
    receipt = dict(schema='border-rider-r171-coat-atlas/1', action=action, key=key, pages=results,
                   frames=len(base_rows), changed_rgb_pixels=changed_pixels, raw_coat_sha256=digest(variant_data),
                   base_layout_sha256=digest(layout_data), shadow_archive_sha256=expected_shadow_hash,
                   frames_tsv_sha256=digest(table), ready_for_install=False)
    (output / 'COAT_ATLAS.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action')
    parser.add_argument('--coat', choices=('Black', 'IronGrey', 'Chestnut', 'Palomino', 'White'))
    parser.add_argument('--shadow-sha256')
    args = parser.parse_args()
    actions = json.loads((BASE / 'inputs.json').read_bytes())['actions']
    if args.action not in {row['id'] for row in actions}:
        parser.error('Choose a frozen action')
    root = HERE / '_work'
    root.mkdir(exist_ok=True)
    shadow_path = root / (args.action + '-shadow.zip')
    raw = BASE / '_work/raw' / args.action
    started = perf_counter()
    if not args.coat:
        cfg = json.loads((BASE / 'inputs.json').read_bytes())['config']['shadow']
        result = build_shadow_archive(shadow_path, raw, (raw / 'frames.json').read_bytes(), cfg)
        result['frames'] = len(result.pop('keys'))
        result['bytes'] = shadow_path.stat().st_size
    else:
        if not args.shadow_sha256:
            parser.error('Supply the observed original shadow archive hash')
        result = pack_coat(args.action, args.coat, raw, BASE / '_work/finished' / args.action,
                           BASE / '_work/atlas' / args.action / 'lower', VARIANTS / '_work/raw/coat' / args.coat / args.action,
                           shadow_path, args.shadow_sha256, (root / 'coat-atlas' / args.coat / args.action).resolve())
    print(json.dumps(dict(result, seconds=perf_counter() - started), indent=2))


if __name__ == '__main__':
    main()
