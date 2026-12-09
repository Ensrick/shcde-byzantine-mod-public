"""Check how the packed upper and lower bow sprites meet in native pixels."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from pack_sprites import verified_track


def pose_rows(folder):
    rows = np.loadtxt(folder / 'frames.tsv', delimiter='\t').reshape(-1, 8, 9)
    return rows[:, :, 7:9]


def upper_image(folder, phase, facing, canvas, ground):
    row = (folder / 'frames.tsv').read_text(encoding='utf8').splitlines()[phase * 8 + facing]
    page, x, y, w, h = [int(n) for n in row.split('\t')[:5]]
    px, py = [float(n) for n in row.split('\t')[5:7]]
    with Image.open(folder / f'page{page}.png') as atlas:
        bottom = atlas.height - y
        crop = atlas.crop((x, bottom - h, x + w, bottom))
    frame = Image.new('RGBA', (canvas, canvas))
    frame.paste(crop, (round(ground[0] - w * px), round(ground[1] - h * (1 - py))))
    return frame


def check(upper, lower, native):
    u = json.loads((upper / 'receipt.json').read_text(encoding='utf8'))
    l = json.loads((lower / 'receipt.json').read_text(encoding='utf8'))
    for folder, receipt in ((upper, u), (lower, l)):
        verified_track(folder, receipt['armour'], receipt['weapon'], receipt['action'] + '_' + receipt['split'])
    assert u['split'] == 'upper' and l['split'] == 'lower'
    assert (u['armour'], u['weapon'], u['source_hash']) == (l['armour'], l['weapon'], l['source_hash'])
    assert u['action'].split('_')[0] == l['action'].split('_')[0]
    assert u['ground_pivot'] == l['ground_pivot']
    assert u['coat']['requested_solid_coat'] == l['coat']['requested_solid_coat']
    upper_seats = pose_rows(upper)
    lower_seats = pose_rows(lower)
    assert np.isfinite(upper_seats).all() and np.isfinite(lower_seats).all()
    displacement = lower_seats[:, None] - upper_seats[None, :]
    assert np.ptp(lower_seats, axis=0).max() > 0.25, 'The lower clock did not move the seat'
    assert np.ptp(upper_seats, axis=0).max() < 0.05, 'The shot clock also moved the lower seat'
    rounded = np.rint(displacement)
    report = dict(pairs=int(np.prod(displacement.shape[:-1])),
                  max_seat_translation_px=float(np.max(np.abs(displacement))),
                  max_axis_rounding_error_px=float(np.max(np.abs(rounded - displacement))))

    # Compare the cross-gait runtime translation with an independently rendered
    # upper pose at that gait. Exclude the join to the saddle from this check.
    proof = json.loads((native / 'frames.json').read_text(encoding='utf8'))
    for field in ('armour', 'weapon', 'source_hash', 'action', 'ground_pivot'):
        assert proof[field] == u[field], field
    assert proof['pilot'] and proof['split'] == 'upper'
    assert proof['coat']['requested_solid_coat'] == u['coat']['requested_solid_coat']
    gait = proof['gait_sample']
    matches, untranslated, native_errors = [], [], []
    for stem in proof['frames']:
        phase, facing = [int(n) for n in stem.split('_')]
        with Image.open(native / (stem + '_colour.png')) as rendered:
            assert rendered.width == rendered.height
            actor = upper_image(upper, phase, facing, rendered.width, u['ground_pivot'])
            source = np.array(actor.getchannel('A'))
            reference = np.array(rendered.getchannel('A'))
            x, y = rounded[gait, phase, facing].astype(int)
            translated = np.roll(source, shift=(-y, x), axis=(0, 1))
            sx, sy = proof['seat_anchors'][stem]
            observed = (sx - u['ground_pivot'][0], sy - (rendered.height - u['ground_pivot'][1]))
            native_errors.append(float(np.max(np.abs(lower_seats[gait, facing] - observed))))
            floor = round(reference.shape[0] - sy - 12)
            a, b = translated[:floor] >= 128, reference[:floor] >= 128
            assert np.any(a) and np.any(b)
            matches.append(float((a & b).sum() / (a | b).sum()))
        original = source[:floor] >= 128
        untranslated.append(float((original & b).sum() / (original | b).sum()))
    report.update(native_anchor_error_px=max(native_errors),
                  upper_silhouette_iou_by_facing=matches,
                  uncorrected_iou_by_facing=untranslated)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('upper', 'lower', 'native'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.upper, args.lower, args.native), indent=2))
