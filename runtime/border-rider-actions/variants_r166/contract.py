"""Complete-appearance promotion gate. A base bank cannot pass as all variants."""
import hashlib
import json
from pathlib import Path

COATS = ['Bay', 'Black', 'IronGrey', 'Chestnut', 'Palomino', 'White']
SHIELDS = ['chi_rho', 'flower_border', 'crescent_star', 'tetragrammatic_cross',
           'four_discs_cross', 'scalloped_star', 'diamond_ring']


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def version(value):
    parts = [int(n) for n in value.split('.')]
    assert 2 <= len(parts) <= 4
    return tuple(parts + [0] * (4 - len(parts)))


def verify_complete(root, runtime_version):
    root = Path(root).resolve()
    assert version(runtime_version) >= version('0.1.3'), 'Full variant selector/save integration is required; the0.1.2 base-only runtime cannot be promoted'
    manifest = json.loads((root / 'variants.json').read_bytes())
    assert manifest['schema'] == 'border-rider-variants-r166/1' and manifest['complete']
    assert manifest['coats'] == COATS and manifest['shields'] == SHIELDS
    assert manifest['selection'] == 'independent remaining pools6+7; exact persisted unit choices and future pools'
    proof = dict(line.split('\t') for line in (root / 'variant-contract.tsv').read_text().splitlines())
    for key, value in [('schema', 'border-rider-variants-r166/1'), ('complete_actions', '29'), ('coat_options', '6'), ('shield_options', '7'), ('layer_entries', '377'), ('layout', 'base-exact'), ('selection', 'independent-saved-pools6+7')]:
        assert proof.get(key) == value, 'Missing runtime variant proof: ' + key
    actions = {}
    for line in (root / 'catalog.tsv').read_text().splitlines():
        key, count, duration = line.split('\t')
        assert key not in actions
        actions[key] = int(count) * 8
    assert len(actions) == 29
    expected = {(axis, key, action) for axis, keys in [('coat', COATS), ('shield', SHIELDS)] for key in keys for action in actions}
    seen = set()
    catalog = (root / 'variant-catalog.tsv').read_text().splitlines()
    assert catalog[0] == 'axis\tkey\taction\tlayer\tdirectory'
    expected_catalog = []
    for row in manifest['layers']:
        axis, key, action = row['axis'], row['key'], row['action']
        identity = axis, key, action
        assert identity in expected and identity not in seen, 'Missing, duplicate or unknown variant entry'
        seen.add(identity)
        layer = 'lower' if axis == 'coat' else 'upper'
        alias = key == ('Bay' if axis == 'coat' else 'chi_rho')
        rel = f'{action}/{layer}' if alias else f'variants/{axis}/{key}/{action}/{layer}'
        assert row['directory'] == rel and row['layer'] == layer and row['alias'] == alias
        expected_catalog.append('\t'.join([axis, key, action, layer, rel]))
        assert row['frames'] == actions[action] and row['alpha_and_layout_exact']
        if not alias:
            assert row['changed_rgb_pixels'] > 0, 'An unchanged placeholder is not a distinct appearance'
        directory = root / rel
        base = root / action / layer
        assert (directory / 'frames.tsv').read_bytes() == (base / 'frames.tsv').read_bytes(), 'Variant changed sprite dimensions/pivots/slots'
        count = 0
        files = {'frames.tsv'}
        while (base / f'page{count}.png').exists():
            for suffix in ['.png', '_m.png']:
                name = f'page{count}{suffix}'
                files.add(name)
                with (base / name).open('rb') as stream:
                    original = stream.read(24)
                with (directory / name).open('rb') as stream:
                    variant = stream.read(24)
                assert original[:8] == variant[:8] == b'\x89PNG\r\n\x1a\n' and original[16:24] == variant[16:24], 'Variant atlas size/header changed'
            count += 1
        assert count > 0 and set(row['files']) == files
        for name, digest in row['files'].items():
            assert sha(directory / name) == digest, 'Changed variant artifact: ' + rel + '/' + name
    assert seen == expected and len(seen) == 377, 'All six horse and seven shield layers are required for every action'
    assert catalog[1:] == expected_catalog, 'Runtime selector and verified variant manifest disagree'
    return dict(actions=29, coat_options=6, shield_options=7, independent_layer_entries=377,
                combinations_per_action=42, installed=False)
