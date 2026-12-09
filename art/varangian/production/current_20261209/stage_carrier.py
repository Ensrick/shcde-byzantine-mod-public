"""Prepare a scoped carrier-art bundle for the maintained exact-hash installer."""
import argparse
import csv
from pathlib import Path
import shutil
import subprocess

from sources import ROOT, WORK, read, sha, write

LOADOUTS = {'danish_axe', 'sword_shield', 'one_hand_axe'}
UNITS = Path('BepInEx/plugins/ByzantineUnits')


def file_hashes(folder, manifest):
    names = {'frames.tsv': manifest['framesSha256'].lower()}
    for index, page in enumerate(manifest['pages']):
        for name, value, suffix in (('name', 'sha256', ''), ('mask', 'maskSha256', '_m')):
            expected = f'page{index}{suffix}.dds'
            if page[name] != expected:
                raise ValueError(f'Unexpected DDS page name: {page[name]}')
            names[expected] = page[value].lower()
    names['manifest.json'] = sha(folder / 'manifest.json')
    if any(sha(folder / name) != digest for name, digest in names.items()):
        raise ValueError(f'DDS atlas hash mismatch: {folder}')
    return names


def slot_keys(table):
    with table.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    keys = {(int(row['slot']), int(row['alt'])) for row in rows}
    if len(rows) != 1184 or len(keys) != 1184:
        raise ValueError(f'{table} does not have 1,184 unique carrier slots')
    return keys


def stage(game, receipt, output):
    if not output.is_relative_to(WORK.resolve()):
        raise ValueError('Output must stay under the owned work directory')
    relative = receipt.relative_to(ROOT).as_posix()
    origin = subprocess.check_output(
        ['git', 'log', '-1', '--format=%H', '--', relative], cwd=ROOT, text=True).strip()
    if not origin or subprocess.check_output(
            ['git', 'diff', '--name-only', 'HEAD', '--', relative], cwd=ROOT).strip():
        raise ValueError('A committed, clean art receipt is required')
    approved = read(receipt)
    if approved.get('visual_gate', {}).get('carrier_passed') is not True:
        raise ValueError('Candidate requires a passing carrier visual check')
    preimage = approved['live']
    if sha(game / UNITS / 'ByzantineUnits.dll') != preimage['sha256'].lower():
        raise ValueError('The live Units DLL has changed since the recorded baseline')
    packed = approved['packed']
    loadout = packed['loadout']
    if (loadout not in LOADOUTS or packed['carrier_frames'] != 1184
            or packed['pattern'] != 'petals' or packed['finish'] != 'steel'):
        raise ValueError('Expected a full default carrier atlas using steel and the petal shield')
    unit = f'Varangian/{loadout}'
    disk_atlas = UNITS / 'units' / unit / 'body_swordsman'
    candidate = (WORK / approved['carrier_dds_directory']).resolve()
    if not candidate.is_relative_to(WORK.resolve()):
        raise ValueError('Qualified DDS files must remain in the owned staging directory')
    old = game / disk_atlas
    old_manifest, new_manifest = (read(folder / 'manifest.json') for folder in (old, candidate))
    if any(manifest['unit'] != unit or manifest['file'] != 'body_swordsman'
           for manifest in (old_manifest, new_manifest)):
        raise ValueError('Wrong loadout in the native manifest')
    old_files, new_files = (file_hashes(folder, manifest)
                            for folder, manifest in ((old, old_manifest), (candidate, new_manifest)))
    if {file.name for file in old.iterdir()} != set(old_files) or old_files.keys() - new_files.keys():
        raise ValueError('Unexpected or retired installed files require a separate transaction')
    if any(read(candidate / 'quality.json')['failures']) or approved['installed_carrier_slot_keys_exact'] != 1184:
        raise ValueError('Candidate is missing the DDS fidelity and identity checks')
    pinned_files = approved['native_dds']['carrier']['file_hashes']
    if any(pinned_files[name] != digest for name, digest in new_files.items()):
        raise ValueError('Candidate differs from the qualified art receipt')
    if sha(candidate / 'quality.json') != pinned_files['quality.json']:
        raise ValueError('DDS fidelity receipt changed')
    if slot_keys(old / 'frames.tsv') != slot_keys(candidate / 'frames.tsv'):
        raise ValueError('Candidate would change the live carrier slot domain')

    output.mkdir(parents=True, exist_ok=False)
    rows = []
    # Publish metadata after the pages and table it addresses.
    for name in (*sorted(new_files.keys() - {'manifest.json'}), 'manifest.json'):
        digest = new_files[name]
        if old_files.get(name) == digest:
            continue
        shutil.copyfile(candidate / name, output / name)
        if sha(output / name) != digest:
            raise ValueError('Staged candidate changed')
        row = dict(target=(disk_atlas / name).as_posix(), source=name, sha256=digest,
                   sourceCommit=origin, version=preimage['version'])
        if name in old_files:
            row['replaces'] = old_files[name]
        rows.append(row)
    if not rows:
        raise ValueError('Candidate is already installed')
    write(output / 'new-files.json', rows)
    write(output.parent / 'expected-targets.json', dict(Game=str(game), Rows=[
        dict(Target=str(game / row['target']), Before=row.get('replaces', '').upper(),
             Candidate=row['sha256'].upper()) for row in rows
    ]))
    print(f'Staged {len(rows)} exact DDS carrier changes for {unit}.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('game', 'receipt', 'output'):
        parser.add_argument(f'--{name}', required=True, type=Path)
    args = parser.parse_args()
    stage(args.game.resolve(), args.receipt.resolve(), args.output.resolve())
