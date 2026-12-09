"""Compare exact shadow pixels and repeated coat compositing on real saved frames."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

import numpy as np
from PIL import Image

from shadow import coverage

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'r164'
sys.path.insert(0, str(BASE))
from export_support import shadow_coverage


def shadow_image(mask, alpha):
    result = Image.new('RGBA', mask.size)
    result.putalpha(mask.point(lambda value: round(value * alpha / 255)))
    return result


def rgba(path):
    with Image.open(path) as image:
        return image.convert('RGBA')


def verified_bytes(path, expected):
    content = path.read_bytes()
    if sha256(content).hexdigest() != expected:
        raise ValueError('Render hash changed: ' + str(path))
    return content


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('standing_aim_3', 'moving_aim_1'))
    parser.add_argument('--full-action', action='store_true')
    args = parser.parse_args()
    raw_dir = BASE / '_work/raw' / args.action
    fin_dir = BASE / '_work/finished' / args.action
    raw_data = (raw_dir / 'frames.json').read_bytes()
    raw = json.loads(raw_data)
    finished = json.loads((fin_dir / 'frames.json').read_bytes())
    cfg = json.loads((BASE / 'inputs.json').read_bytes())['config']['shadow']
    assert raw['complete'] and finished['complete'] and raw['action'] == args.action
    assert finished['raw_receipt_sha256'] == sha256(raw_data).hexdigest()
    size = tuple(raw['camera']['canvas'])
    assert size == (384, 384) and cfg['supersample'] == 3
    selected = set(range(64)) if args.full_action else {0, 15, 32, 58, 63}
    rows = [r for r in raw['frames'] if r['phase_index'] in selected]
    assert len(rows) == len(selected) * 8
    original = {r['key']: r for r in finished['frames']}
    naive, unique, coat_copies = [], [], []
    aggregate = sha256()
    for frame in rows:
        with np.load(raw_dir / frame['shadow_geometry'], allow_pickle=False) as geometry:
            points = geometry['points']
            triangles = geometry['triangles']
        start = perf_counter()
        a = shadow_coverage(points, triangles, size, cfg['supersample'])
        naive.append(perf_counter() - start)
        start = perf_counter()
        b = coverage(points, triangles, size, cfg['supersample'])
        unique.append(perf_counter() - start)
        assert a.tobytes() == b.tobytes(), ('Shadow changed', frame['key'])
        aggregate.update(b.tobytes())

        lower = frame['images']['lower']
        lower_path = raw_dir / lower['path']
        verified_bytes(lower_path, lower['sha256'])
        raw_beauty = rgba(lower_path)
        old = original[frame['key']]['images']['lower']
        finished_path = fin_dir / old['path']
        verified_bytes(finished_path, old['sha256'])
        expected = rgba(finished_path)
        start = perf_counter()
        shadow = shadow_image(b, cfg['alpha'])
        # Variant recipes change 3D colour only. One exact shadow can serve
        # Bay and all five coat inputs while the phase/facing is in memory.
        outputs = [Image.alpha_composite(shadow, raw_beauty) for _ in range(6)]
        coat_copies.append(perf_counter() - start)
        assert all(img.tobytes() == expected.tobytes() for img in outputs), frame['key']

    old_seconds = sum(naive)
    fast_seconds = sum(unique)
    print(json.dumps(dict(action=args.action, pairs=len(rows), same_filtered_shadow_pixels=True,
                          same_rgba_finished_pixels=True, shadow_pixel_sha256=aggregate.hexdigest(),
                          old_shadow_seconds=old_seconds, unique_shadow_seconds=fast_seconds,
                          old_shadow_median_seconds=median(naive), unique_shadow_median_seconds=median(unique),
                          six_composites_seconds=sum(coat_copies), raster_speedup=old_seconds / fast_seconds,
                          six_coat_shadow_work_speedup=(old_seconds * 6) / (fast_seconds + sum(coat_copies)),
                          scope='Existing base art with six copies of the base beauty to test shadow reuse. No new colour variants rendered.'), indent=2))


if __name__ == '__main__':
    main()
