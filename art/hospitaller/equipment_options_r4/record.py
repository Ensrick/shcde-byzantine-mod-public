"""Validate preserved private inputs and record sanitized, bounded review evidence."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--shield-root', type=Path, required=True)
    p.add_argument('--downloads', type=Path, required=True)
    args = p.parse_args()
    load = lambda name: json.loads((args.root / name).read_text())
    sword = load('sword_d/sword.json')
    bank = load('shields_b/shields.json')
    fit = load('fit_b/fit.json')
    audit = load('fit_b/audit.json')
    failed = load('fit_a/audit.json')
    publication = load('publish_b/checks.json')
    bank_checks = load('bank_checks.json')
    assert len(bank_checks['saved_selections']) == 36 and bank_checks['invalid_choices_refused_without_mutation'] == 3
    source_intake = load('intake/intake.json')
    shield_intake = json.loads((args.shield_root / 'intake_a/intake.json').read_text())
    inputs = [source_intake] + [r for r in shield_intake if r['id'] in ('N1', 'N2', 'C')]
    for record in inputs:
        assert sha(args.downloads / record['source']) == record['sha256'], record['source']
    assert sha(args.root / 'sword_d/nordling_arming_hybrid.blend') == sword['candidate_sha256']
    assert sha(args.root / 'shields_b/shield_choices.blend') == bank['candidate_sha256']
    assert sha(args.root / 'fit_b/foot_equipment_r4.blend') == fit['candidate_sha256']
    assert failed['bounded_sword_hand_gate'] == 'FAIL' and failed['maximum_metal_hand_crossings'] == 243
    assert audit['bounded_sword_hand_gate'] == 'PASS' and audit['maximum_metal_hand_crossings'] == 0
    assert not audit['original_meshes_changed'] and not audit['lost_source_actions']
    render = load('shield_views_a/render.json')
    assert len(render['selections']) == 36
    expected = {(s, c, p) for s in bank['shapes'] for c in ('hospitaller', 'templar', 'jerusalem')
                for p in ('white_on_team', 'team_on_white', 'quartered')}
    actual = {(r['shape'], r['cross'], r['pattern']) for r in render['selections']}
    assert actual == expected
    for record in publication['published']:
        assert sha(args.downloads / record['name']) == record['sha256']
    views = {}
    for directory in ('shield_views_a', 'shield_side_masks_b', 'sword_views_b', 'foot_views_b', 'grip_views_b'):
        views[directory] = [dict(file=f.name, sha256=sha(f)) for f in sorted((args.root / directory).glob('*.png'))]
    receipt = dict(schema='crusader-equipment-options/4', date='2026-10-08', status='PROPOSED_LOCAL_3D_REVIEW',
        source_archives=[{k: r[k] for k in ('source', 'sha256')} for r in inputs],
        sword=sword, shield_bank=bank, fitted_kit=fit, actual_hand_audit=audit,
        bank_checks=bank_checks,
        red_baseline=dict(scene_sha256=load('fit_a/fit.json')['candidate_sha256'], metal_hand_crossings=243,
                          audit_sha256=sha(args.root / 'fit_a/audit.json'), gate='FAIL: pommel/glove crowding'),
        final_render_images=views, publication=publication,
        author_review='Pending. No prior two-handed or mounted approval is superseded.',
        installed_game_changes=0,
        provenance={'donor_D': 'leeeck / Arming Sword 241012 / CC BY4.0; existing primary verification in sword_options_r1/manifest.json',
                    'new_sources': 'Nordling and two new heaters: source rights unresolved; private review only, no public promotion',
                    'clean_triangle': 'Previously credited sheffrator source; retain current boss/rim-free version',
                    'original_kite': 'Purchased original Crusader kit; preserve existing rights record'},
        coverage_limits=fit['limitations'])
    (HERE / 'manifest.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('PASS: 36 paint selections, actual RED243/GREEN0 metal contacts, original meshes/rig preserved, four source archives and five Downloads outputs match recorded hashes.')


if __name__ == '__main__':
    main()
