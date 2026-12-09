"""Pack the reachable moving horse phases into the existing dense atlas format."""

import argparse
import csv
from hashlib import file_digest
import json
from pathlib import Path
from time import perf_counter

from PIL import Image

from render_demand import BASE, HERE, phase_map


HEADER = ('slot', 'alt', 'page', 'x', 'y', 'w', 'h', 'pivot_x', 'pivot_y', 'ppu')


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def source_boxes(folder, manifest):
    path = folder / 'frames.tsv'
    if digest(path) != manifest['frames_tsv_sha256']:
        raise ValueError('Original atlas table hash changed')
    with path.open(newline='', encoding='utf8') as stream:
        table = csv.reader(stream, delimiter='\t')
        if tuple(next(table)) != HEADER:
            raise ValueError('Unexpected source atlas table')
        source = list(table)
    rows = {int(row[0]): row for row in source}
    if len(source) != len(rows) or set(rows) != set(range(64 * 8)):
        raise ValueError('Expected a complete moving horse atlas')
    return rows


def layout(rows, active):
    width, limit = 4096, 4096
    x = y = 2
    row_height = 0
    locations = {}
    for slot in sorted(active):
        w, h = map(int, rows[slot][5:7])
        if x + w + 2 > width:
            x, y, row_height = 2, y + row_height + 2, 0
        if y + h + 2 > limit:
            raise ValueError('Expected one compact 4096px page')
        locations[slot] = (x, y)
        x += w + 2
        row_height = max(row_height, h)
    size = (width, ((y + row_height + 65) // 64) * 64)
    return locations, size


def copy_and_verify(folder, manifest, key, hash_key, output, rows, locations, size):
    started = perf_counter()
    pages = {}
    for index, page in enumerate(manifest['pages']):
        path = folder / page[key]
        if path.parent != folder or digest(path) != page[hash_key]:
            raise ValueError(f'Original atlas page changed: {path.name}')
        with Image.open(path) as image:
            if tuple(page['size']) != image.size or image.mode != 'RGBA':
                raise ValueError('Unexpected page dimensions or mode')
            pages[index] = image.copy()

    def crops():
        for slot, (left, top) in locations.items():
            page, x, bottom, w, h = map(int, rows[slot][2:7])
            src = pages[page]
            y = src.height - bottom - h
            if min(x, y) < 0 or min(w, h) < 1 or x + w > src.width or y + h > src.height:
                raise ValueError(f'Source crop is outside the atlas at slot {slot}')
            yield src.crop((x, y, x + w, y + h)), (left, top, left + w, top + h)

    with Image.new('RGBA', size) as atlas:
        for tile, box in crops():
            atlas.paste(tile, box[:2])
        with output.open('xb') as stream:
            atlas.save(stream, format='PNG', compress_level=4)
    with Image.open(output) as saved:
        for original, box in crops():
            if original.tobytes() != saved.crop(box).tobytes():
                raise ValueError(f'Atlas changed a reachable {key} crop at {box}')
    return perf_counter() - started


def pack(folder, output, action, demand):
    if not action.startswith('moving_aim_') or demand['schema'] != 'border-rider-render-demand/1':
        raise ValueError('Expected an audited moving horse clock')
    phase_slots = phase_map(action, 64, 'lower', demand['movingLowerPhases'])
    aliases = [source * 8 + facing for source in phase_slots for facing in range(8)]
    manifest = json.loads((folder / 'manifest.json').read_bytes())
    if (manifest['schema'], manifest['action'], manifest['layer']) != ('border_rider_action_atlas/1', action, 'lower'):
        raise ValueError('Unexpected source atlas manifest')
    rows = source_boxes(folder, manifest)
    locations, size = layout(rows, set(aliases))
    output.mkdir(exist_ok=False)
    elapsed = {}
    for key, hash_key, filename in (('file', 'sha256', 'page0.png'), ('mask', 'mask_sha256', 'page0_m.png')):
        elapsed[key] = copy_and_verify(folder, manifest, key, hash_key, output/filename, rows, locations, size)
    with (output / 'frames.tsv').open('x', encoding='utf8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(HEADER)
        for slot, source in enumerate(aliases):
            row = rows[source]
            x, y = locations[source]
            writer.writerow([slot, row[1], 0, x, size[1] - y - int(row[6]), *row[5:]])
    report = dict(schema='border-rider-moving-lower-atlas-proof/1', action=action,
                  original_pages=[page['size'] for page in manifest['pages']], compact_page=size,
                  original_pixel_area=sum(page['size'][0]*page['size'][1] for page in manifest['pages']),
                  compact_pixel_area=size[0]*size[1], reachable_frames_verified=len(locations), dense_rows=len(aliases),
                  elapsed_seconds=elapsed, reachable_beauty_and_mask_exact=True,
                  source_manifest_sha256=digest(folder/'manifest.json'), frame_table_sha256=digest(output/'frames.tsv'),
                  beauty_sha256=digest(output/'page0.png'), mask_sha256=digest(output/'page0_m.png'),
                  upper_and_anchor_changes=0, installed=False)
    with (output / 'result.json').open('x', encoding='utf8') as stream:
        json.dump(report, stream, indent=2)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=[f'moving_aim_{i}' for i in range(8)])
    parser.add_argument('route_json', type=Path)
    args = parser.parse_args()
    report = pack(BASE/'_work/atlas'/args.action/'lower', HERE/'_work'/f'compacted-{args.action}',
                  args.action, json.loads(args.route_json.read_bytes()))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
