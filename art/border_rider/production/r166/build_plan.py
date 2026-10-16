"""Freeze the approved appearance recipes, not additional motion/model edits."""
import hashlib
import json
from pathlib import Path

O = Path(__file__).resolve().parent
R = O.parents[3]


def sha(p):
    with Path(p).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    assert not (O / 'plan.json').exists(), 'A running/frozen plan must never be replaced'
    base = json.loads((O.parent / 'r165/plan.json').read_bytes())
    recipes = dict(base['recipe_hashes'])
    for relative, digest in recipes.items():
        assert sha(R / relative) == digest, 'Existing base recipe changed: ' + relative
    approval_paths = ['art/border_rider/review/horse_coats_r140/AUTHOR_APPROVAL_2026-10-09.json',
                      'art/border_rider/review/sentinel_shields_r141/AUTHOR_APPROVAL_2026-10-10.json']
    coats = ['Bay', 'Black', 'IronGrey', 'Chestnut', 'Palomino', 'White']
    shields = ['chi_rho', 'flower_border', 'crescent_star', 'tetragrammatic_cross',
               'four_discs_cross', 'scalloped_star', 'diamond_ring']
    registry = R / 'art/sentinel/shield_patterns_r15/APPROVED_PATTERNS.json'
    selected = []
    for key in shields:
        row = next(row for row in json.loads(registry.read_bytes())['patterns'] if row['key'] == key and not row.get('excluded'))
        relative = 'art/sentinel/' + row['candidate']
        assert sha(R / relative) == row['candidate_sha256']
        recipes[relative] = row['candidate_sha256']
        selected.append(dict(key=key, candidate=relative, candidate_sha256=row['candidate_sha256']))
    extras = approval_paths + ['art/horse/kenchoo_coats/six_coats_r49/material_coats.py',
        'art/horse/kenchoo_coats/apply_coat.py', 'art/horse/kenchoo_coats/_work/textures/manifest.json',
        'art/border_rider/review/sentinel_shields_r141/material_variants.py',
        registry.relative_to(R).as_posix(), 'runtime/border-rider-actions/variants_r166/contract.py',
        'runtime/border-rider-actions/prepare_art.py']
    textures = json.loads((R / 'art/horse/kenchoo_coats/_work/textures/manifest.json').read_bytes())
    for row in textures['coats'].values():
        path = R / 'art/horse/kenchoo_coats/_work/textures' / row['filename']
        assert sha(path) == row['sha256']
        extras.append(path.relative_to(R).as_posix())
    extras.extend(p.relative_to(R).as_posix() for p in O.glob('*.py'))
    recipes.update({relative: sha(R / relative) for relative in extras})
    plan = dict(schema='border-rider-r166-complete-variants/1', base_source_commit=base['source_commit'],
        actions=base['actions'], coats=coats, shields=shields, selected_shield_sources=selected,
        source_approvals={p: sha(R / p) for p in approval_paths}, recipe_hashes=recipes,
        expected_changed_layer_jobs=319, expected_total_layer_entries=377,
        source_model_and_motion_changed=False, geometry_shadow_reused=True,
        minimum_free_disk_bytes=25*1024**3, launch_free_memory_bytes=12*1024**3,
        auxiliary_launch_free_memory_bytes=3*1024**3, live_free_memory_reserve_bytes=2*1024**3,
        workers=1, cpu_threads=2, installed=False,
        runtime_review='pending actual export; no base-only test promotion',
        estimate='Forward base pilot raw575.8s for512 pairs. Changed layer native timing not yet measured;319 jobs can take many hours. No completion ETA asserted.')
    (O / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n', encoding='utf8')
    print('FROZEN', len(recipes), 'recipe/input hashes;', len(plan['actions']), 'approved actions;6 coats7 shields;319 native layer jobs')


if __name__ == '__main__':
    main()
