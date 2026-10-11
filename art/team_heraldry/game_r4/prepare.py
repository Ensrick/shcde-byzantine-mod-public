"""Freeze actual installed art and the existing Hoplite motion recipe for a test export."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(2 ** 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--game', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    assert not (out / 'plan.json').exists(), 'Use a fresh test export directory'
    plugins = args.game / 'BepInEx/plugins'
    scope = [('ByzantinePreview', 'Hoplite'), ('ByzantineUnits', 'Sentinel'),
             ('ByzantineUnits', 'Vanguard'), ('ByzantineUnits', 'IconBearer'),
             ('ByzantineIconBearer', 'IconBearerAttacks')]
    # Resolve the actual private provider instead of assuming its folder name.
    private = list(plugins.glob('ByzantineIconBear*/attacks'))
    assert len(private) == 1, [str(p) for p in private]
    victory = private[0].parent / 'victory'
    assert victory.is_dir(), 'Installed private Cheer bank missing'
    scope = scope[:4]
    dirs = [plugins / plugin / 'units' / unit for plugin, unit in scope] + private + [victory]
    assert all(p.is_dir() for p in dirs), [str(p) for p in dirs]
    baseline = out / 'baseline'
    baseline.mkdir()
    inventories, tracks = {}, []
    for folder in dirs:
        for path in sorted(folder.rglob('*')):
            if path.is_file():
                key = path.relative_to(args.game).as_posix()
                inventories[key] = {'sha256': sha(path), 'bytes': path.stat().st_size}
                if path.name in ('frames.tsv', 'manifest.json', 'appearances.txt', 'assets.sha256', 'provenance.json'):
                    dest = baseline / key
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, dest)
                if path.name == 'manifest.json':
                    doc = json.loads(path.read_bytes())
                    tracks.append({'directory': path.parent.relative_to(args.game).as_posix(),
                                   'manifest_sha256': inventories[key]['sha256'],
                                   'frames': doc.get('frames'), 'pages': len(doc.get('pages', []))})
    provider_dirs = {dirs[0].parents[1], dirs[1].parents[1], private[0].parent}
    assemblies = {}
    for folder in provider_dirs:
        for path in list(folder.glob('*.dll')) + list(folder.glob('info.json')):
            key = path.relative_to(args.game).as_posix()
            assemblies[key] = sha(path)
            dest = baseline / key
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)
    r50 = ROOT / 'art/hoplite/game_ready_r50'
    frozen = json.loads((r50 / 'inputs.json').read_bytes())
    for name, expected in frozen['inputs'].items():
        assert sha(ROOT / name) == expected, ('R50 source changed', name)
    for pattern, record in frozen['patterns'].items():
        assert sha(ROOT / record['scene']) == record['sha256'], pattern
        if pattern in ('chi_rho', 'four_discs_cross', 'tetragrammatic_cross', 'scalloped_star'):
            path = Path('C:/CodexArtReviews/hoplite_shield_gold_r52/candidates') / pattern / ('hoplite_' + pattern + '.blend')
            assert path.is_file()
            record.update(scene=str(path), sha256=sha(path))
    frozen['external_out'] = str(out / 'Hoplite')
    frozen['r50_geometry_root'] = 'C:/CodexArtReviews/hoplite_game_ready_r50'
    frozen['installed'] = False
    frozen['author_request'] = 'Get those in-game before I approve, and we will use this from now on if it looks good in-game'
    (out / 'hoplite_inputs.json').write_text(json.dumps(frozen, indent=2) + '\n')
    config = (r50 / 'sprite_config.json').read_bytes()
    (out / 'hoplite_config.json').write_bytes(config)
    plan = {'schema': 'team_heraldry_test_export/1', 'game': str(args.game), 'output': str(out),
            'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'author_authorization': frozen['author_request'],
            'stage': 'Test export authorized before approval; standard/material look provisional; live verdict pending',
            'art_directories': [p.relative_to(args.game).as_posix() for p in dirs],
            'installed_assets': inventories, 'installed_assemblies': assemblies, 'tracks': tracks,
            'r3_materials_sha256': sha(HERE.parent / 'color_standard_r3/materials.py'),
            'yellow_materials_sha256': sha(HERE.parent / 'yellow_r1/materials.py'),
            'unchanged': 'Current motion, gameplay, scaling, ladder, audio, native palettes and other units'}
    (out / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    print('Frozen installed baseline:', len(inventories), 'assets,', len(tracks), 'track manifests,', len(assemblies), 'provider files')


if __name__ == '__main__':
    main()
