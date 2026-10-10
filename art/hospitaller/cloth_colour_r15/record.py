"""Seal actual saved material copies and native matched review outputs."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def validate(records):
    for kind in ('quiet', 'inspection'):
        r = records[kind]
        assert r['state'] == 'PROPOSED material-only'
        assert r['saved_protection_exact']
        assert r['white_cross_native_mask_original_materials_preserved']
        assert r['live_physics'] == 0
        assert {v['role'] for v in r['targets'].values()} == {'coat', 'cloak', 'mantle', 'shield'}
        assert all(v['original'] != v['candidate'] for v in r['targets'].values())
        assert all(r['preserved_counts'][name] > 0 for name in
            ('meshes', 'actions', 'objects', 'drivers', 'images', 'materials'))
        assert r['red_linear_gain'] == 1.25 and r['outer_linear_gain'] == 1.12
    render, media = records['render'], records['media']
    assert render['source_sha256'] == records['quiet']['candidate_sha256'] == media['candidate_sha256']
    assert len(render['files']) == 100 and len(media['published']) == 5
    assert media['mask_alpha_exact'] and media['zero_mask_tint_exact']
    assert media['static_material_review'] and media['author_verdict'] == 'pending'
    assert len(media['changes']) == 15
    assert len(media['metrics']) == 30
    assert records['quiet']['palette_sha256'] == records['inspection']['palette_sha256'] == render['palette_sha256']


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    paths = dict(quiet=a.root/'quiet_b/material.json', inspection=a.root/'inspection_b/material.json',
        render=a.root/'views_b/render.json', media=a.root/'media_b/media.json')
    records = {name: load(path) for name, path in paths.items()}
    validate(records)
    tests = load(a.root/'receipt_tests.json')
    assert tests['actual_receipts_passed'] and len(tests['rejected']) == 4
    for kind in ('quiet', 'inspection'):
        r = records[kind]
        assert sha(r['source']) == r['source_sha256']
        assert sha(r['candidate']) == r['candidate_sha256']
    for output in records['render']['files']:
        assert sha(output['path']) == output['sha256']
    for output in records['media']['published']:
        assert sha(output['path']) == output['sha256'] == sha(output['published'])
    assert sha(paths['render']) == records['media']['render_sha256']
    evidence = [*paths.values(), a.root/'source_materials.json', a.root/'quiet_b/bake.json',
        a.root/'inspection_b/bake.json', a.root/'quiet_b.log', a.root/'inspection_b.log',
        a.root/'views_b.log', a.root/'quiet_a.log', a.root/'quiet_a/cloth_colour_r15.blend',
        a.root/'build_a_original_material_loss.py', a.root/'receipt_tests.json']
    manifest = dict(issue='X-ORDERS-03', date='2026-10-10',
        status='PROPOSED; author colour verdict pending',
        request='Red slightly too dark; cloak/mantle slightly darker than coat.',
        baseline_commit='cf1a7b24cc', material_copies={k: records[k] for k in ('quiet', 'inspection')},
        comparison=dict(native_cameras=records['render']['views'], native_renders=100,
            renderer='Cycles; same native atlas light recipe and pose on both sides',
            cloak_mantle_states=['ON', 'OFF'], separately_rendered_profiles=['red', 'blue', 'black'],
            native_colours=8, game_camera_readability_height=96,
            readability_is_installed_scale=False, palette_sha256=records['render']['palette_sha256'],
            alpha_and_masks_exact=True, zero_mask_tint_exact=True,
            measured_regions=records['media']['metrics'], measured_changes=records['media']['changes']),
        media=records['media']['published'],
        receipt_tests=tests,
        evidence=[dict(path=str(path), sha256=sha(path)) for path in evidence],
        review='Static material self-review is separate from motion/cloth/full-bank acceptance.',
        installation='NONE; no sprites/runtime/config/install/game/desktop',
        remaining=['Author colour verdict', 'Full animation/material-bank export and review',
            'Existing body/cloth and loop debt', 'Rights/export/runtime/game'],
        rollback='Reassign each recorded original material; original shaders/textures retained with fake users.',
        failure='Quiet A omitted orphaned original material during save; rejected before publication. '
            'B retains originals and passes full saved mesh/key/UV/weight/action/object/driver/image/shader comparison.')
    a.out.write_text(json.dumps(manifest, indent=2)+'\n')
    print('SEALED ACTUAL MATERIAL EVIDENCE', a.out)


if __name__ == '__main__':
    main()
