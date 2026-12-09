"""Verify one action's current base layers before spending Blender time on its variants."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from render_demand import BASE, VARIANTS

sys.path.insert(0, str(BASE.parent / 'r165'))
from run_bank import ex, semantic_receipt, sha


def verify(action):
    source = BASE.parents[3] / action['candidate']
    if sha(source) != action['candidate_sha256']:
        raise ValueError(f"Approved action scene changed: {action['id']}")
    work = BASE / '_work'
    raw_folder = work / 'raw' / action['id']
    finished_folder = work / 'finished' / action['id']
    atlas_folder = work / 'atlas' / action['id']
    raw = ex.raw_receipt(raw_folder, action, sha(BASE/'render.py'), sha(BASE/'inputs.json'))
    finished = ex.finished_receipt(finished_folder, raw_folder/'frames.json', sha(BASE/'finish.py'))
    packed = ex.packed_receipts(atlas_folder, finished_folder/'frames.json', action['samples'] * 8)
    semantics = semantic_receipt(action)
    if any(receipt is None for receipt in (raw, finished, packed, semantics)):
        raise ValueError(f"Missing base action prerequisite: {action['id']}")

    expected = {(phase, facing) for phase in range(action['samples']) for facing in action['facings']}
    for receipt in (raw, finished, semantics):
        rows = receipt['frames']
        if len(rows) != len(expected) or {(r['phase_index'], r['horse_facing']) for r in rows} != expected:
            raise ValueError('Action receipt has incomplete phases or facings')

    semantic_dir = work/'semantic'/action['id']
    for row in semantics['frames']:
        ref = row['images']['lower']
        image_path = semantic_dir / ref['path']
        if image_path.parent != semantic_dir or sha(image_path) != ref['sha256']:
            raise ValueError(f"Changed layer validation image: {row['key']}")
        with Image.open(image_path) as image:
            a = np.asarray(image.convert('RGBA'))
        visible = a[:, :, 3] > 32
        upper = (a[:, :, 0] > 128) & (a[:, :, 2] < 64) & visible
        lower = (a[:, :, 2] > 128) & (a[:, :, 0] < 64) & visible
        if np.any(upper) or not np.any(lower):
            raise ValueError(f"Invalid lower-layer isolation: {row['key']}")

    appearances = json.loads((VARIANTS/'plan.json').read_bytes())
    return dict(schema='border-rider-independent-action-input/1', action=action['id'],
                source_sha256=action['candidate_sha256'], checked_semantic_frames=len(expected),
                upper_pixels_in_lower=0,
                inputs={folder.relative_to(BASE).as_posix(): sha(folder/'frames.json')
                        for folder in (raw_folder, finished_folder, semantic_dir)},
                atlas_manifests={layer:sha(atlas_folder/layer/'manifest.json') for layer in ('lower','upper')},
                appearances=dict(coats=appearances['coats'],shields=appearances['shields']),
                release_qualified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action')
    args = parser.parse_args()
    candidate = next((a for a in json.loads((BASE/'inputs.json').read_bytes())['actions']
                      if a['id'] == args.action), None)
    if candidate is None:
        parser.error('Unknown frozen action')
    print(json.dumps(verify(candidate), indent=2))


if __name__ == '__main__':
    main()
