"""The easier-to-read preview must retain every original native panel pixel."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--grid', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    original, grid = [json.loads(path.read_text()) for path in (args.original, args.grid)]
    assert original['candidate_sha256'] == grid['candidate_sha256']
    assert len(original['outputs']) == len(grid['outputs']) == 41
    assert original['animations'][0]['frame_durations_ms'] == grid['animations'][0]['frame_durations_ms']
    layout = grid['layout']
    width, height = layout['panel_width'], layout['panel_height']
    checked = 0
    failures = []
    for row, other in zip(original['outputs'], grid['outputs']):
        assert row['source_phase'] == other['source_phase']
        for item in (row, other):
            assert hashlib.sha256(Path(item['path']).read_bytes()).hexdigest() == item['sha256']
        first, second = [np.asarray(Image.open(item['path']).convert('RGB')) for item in (row, other)]
        for view in range(6):
            x, y = (view % 3) * width, 58 + (view // 3) * (height + layout['row_gap'])
            difference = np.any(first[58:58 + height, view * width:(view + 1) * width] !=
                                second[y:y + height, x:x + width], axis=2)
            if np.any(difference):
                coords = np.argwhere(difference)
                failures.append(dict(phase=row['source_phase'], view=view, pixels=len(coords),
                                     panel_yx_min=coords.min(0).tolist(), panel_yx_max=coords.max(0).tolist()))
            checked += 1
    args.out.write_text(json.dumps(dict(status='FAIL panel pixels altered' if failures else 'PASS exact native panels and playback timing retained',
        candidate_sha256=grid['candidate_sha256'], frames=41, view_panels=checked,
        original_media_sha256=hashlib.sha256(args.original.read_bytes()).hexdigest(),
        grid_media_sha256=hashlib.sha256(args.grid.read_bytes()).hexdigest(),
        failures=failures, boundary='Actual source PNG panels and decoded writer timing; not anatomy, cloth or author acceptance.'), indent=2) + '\n')
    assert not failures, failures[:1]
    print('PASS', checked, 'unaltered native view panels; same playback timing')


if __name__ == '__main__':
    main()
