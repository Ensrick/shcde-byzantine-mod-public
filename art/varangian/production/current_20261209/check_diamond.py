"""Check the original boss clearance and radial UVs without opening a scene."""
import ast

import numpy as np
from PIL import Image

from sources import HERE, ROOT, WORK, read, sha, write

R2 = WORK.parent / 'round_shield_helmet_r2'


def main():
    inputs = read(HERE / 'INPUTS.json')
    library = ROOT / inputs['appearance']['library']
    assert sha(library) == inputs['appearance']['library_sha256']
    review_path = ROOT / inputs['appearance']['displayed_receipt']
    assert sha(review_path) == inputs['appearance']['displayed_receipt_sha256']
    review = read(review_path)
    pattern = review['texture']['variants']['diamond']
    source = ROOT / pattern['art']
    assert sha(source) == pattern['art_sha256']
    for name, expected in pattern['files'].items():
        assert sha(R2 / 'textures' / name) == expected
    audit = read(R2 / 'probe.json')
    reviewed_fall = next(item for item in inputs['actions']
                         if item['loadout'] == 'danish_axe' and item['state'] == 'deathC')
    assert audit['source_sha256'] == reviewed_fall['scene_sha256']
    assert sha(ROOT / reviewed_fall['scene']) == audit['source_sha256']
    parts = audit['shield_components']
    assert sorted(len(part['ids']) for part in parts) == [128, 145, 256, 322]
    board_radius = next(part['radius_m'] for part in parts if len(part['ids']) == 128)
    max_boss_radius = max(part['radius_m'] for part in parts if len(part['ids']) in (145, 322))
    annulus_inner_radius = .117  # Original R2 petal paint mesh inner radius.
    assert max_boss_radius < annulus_inner_radius
    with Image.open(source) as image:
        rgba = np.asarray(image.convert('RGBA'))
    y, x = np.nonzero(rgba[:, :, 3])
    half = rgba.shape[0] / 2
    distance = np.hypot(x + .5 - half, y + .5 - half) * board_radius / half
    min_motif_radius = float(distance.min())
    assert min_motif_radius - annulus_inner_radius > .08

    # Evaluate the exact production policy constant without importing Blender.
    declarations = ast.parse((HERE / 'render.py').read_text(encoding='utf-8')).body
    assignment = next(node for node in declarations if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == 'BOSSED_PATTERNS'
                              for target in node.targets))
    assert isinstance(assignment.value, ast.Call) and assignment.value.func.id == 'frozenset'
    patterns = ast.literal_eval(assignment.value.args[0])
    assert set(patterns) == {'petals', 'diamond'}
    write(WORK / 'diamond_uv_check.json', dict(
        source_scene_sha256=audit['source_sha256'], library_sha256=sha(library),
        original_boss_vertices=sum(len(part['ids']) for part in parts if len(part['ids']) in (145, 322)),
        original_board_vertices=sum(len(part['ids']) for part in parts), boss_radius_m=max_boss_radius,
        paint_inner_radius_m=annulus_inner_radius, minimum_diamond_radius_m=min_motif_radius,
        clearance_m=min_motif_radius-max_boss_radius, bossed_patterns=sorted(patterns),
        scope='Frozen Danish geometry and diamond artwork radii. Renderer and game playback pending.'))
    print(f'Nearest diamond pigment clears the original boss by {min_motif_radius-max_boss_radius:.3f} m.')


if __name__ == '__main__':
    main()
