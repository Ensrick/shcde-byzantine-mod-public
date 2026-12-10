"""Read existing checkpoint packets without rewriting a bank or rendering a baseline."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[2]
CORE = '826179ba507e59334417179da7214797dd2d8a75'
FROZEN = ROOT / 'art/cataphract/production/full_variants_20261028'
committed_reader = None
SCENARIOS = {'lance_walk': [74, 75], 'mace_walk': [127]}


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def pin(path):
    path = Path(path).resolve()
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path)}


def save(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def frozen_sources(recipe):
    assert recipe['producer_commit'] == CORE
    assert sha(FROZEN / 'inputs.json') == recipe['input_catalog_sha256']
    sources = {}
    for name, digest in recipe['recipe_sha256'].items():
        path = FROZEN / name
        assert path.parent == FROZEN, name
        sources[path] = digest
    # Fast workers already pin and load this helper. Standalone readers keep
    # their own source set and the original per-file verification path.
    if committed_reader is None:
        for path, digest in sources.items():
            assert sha(path) == digest, path.name
            canonical = subprocess.check_output(
                ['git', '-C', str(ROOT), 'show', CORE + ':' + path.relative_to(ROOT).as_posix()])
            assert path.read_bytes().replace(b'\r\n', b'\n') == canonical, path.name
        return
    with committed_reader(ROOT, CORE, sources) as committed:
        for path, digest in sources.items():
            canonical = committed(path.relative_to(ROOT).as_posix())
            maximum = len(canonical) + canonical.count(b'\n')
            with path.open('rb') as stream:
                raw = stream.read(maximum + 1)
            assert len(raw) <= maximum, path.name
            assert hashlib.sha256(raw).hexdigest() == digest, path.name
            assert raw.replace(b'\r\n', b'\n') == canonical, path.name


def packet(data, index, slot, *, closed):
    with Path(index).open('rb') as table, Path(data).open('rb') as stream:
        skip = 0
        if closed:
            magic, count = struct.unpack('<4sI', table.read(8))
            assert magic == b'CIX1' and 0 <= slot < count
            skip = 8
        table.seek(skip + slot * 44)
        row = table.read(44)
        assert len(row) == 44, 'Truncated checkpoint index'
        offset, length = struct.unpack('<qI', row[:12])
        assert offset >= 0 and 8 <= length <= 64 * 1024 * 1024
        assert offset + length <= Path(data).stat().st_size
        stream.seek(offset)
        value = stream.read(length)
        assert len(value) == length and hashlib.sha256(value).digest() == row[12:], 'Checkpoint packet hash mismatch'
        assert value[:4] in (b'CLY1', b'CSH1')
        return value


def protected(bank):
    files = []
    for action in SCENARIOS:
        folder = bank / action
        for path in sorted(folder.iterdir()):
            if path.is_file() and (path.name in ('recipe.json', 'progress.json', 'receipt.json') or
                                  path.name.endswith(('.bin', '.bin.idx', '.bin.partial', '.idx.partial'))):
                files.append(pin(path))
    return files


def extract(bank, output, evidence):
    assert output.resolve().is_relative_to(Path('C:/CodexArtReviews').resolve())
    output.mkdir(parents=True, exist_ok=False)
    evidence.mkdir(parents=True, exist_ok=False)
    before = protected(bank)
    save(evidence / 'completed_work_before.json', before)
    rows, scenarios, provenance = [], [], []
    for action, phases in SCENARIOS.items():
        folder = bank / action
        progress = read(folder / 'progress.json')
        assert progress['producer_commit'] == CORE and progress['phases_done'] > max(phases)
        recipe = read(folder / 'recipe.json')
        frozen_sources(recipe)
        closed = (folder / 'receipt.json').exists()
        if closed:
            receipt = read(folder / 'receipt.json')
            assert not receipt['partial'] and receipt['producer'] == recipe and len(receipt['banks']) == 80
            keys = [row['key'] for row in receipt['banks']]
            canvas = receipt['native_canvas']
        else:
            keys = sorted(path.name[:-len('.bin.partial')] for path in folder.glob('*.bin.partial'))
            canvas = read(ROOT / 'art/cataphract/review/sprite_pilot_r96/sprite_config.json')['canvas']
        assert len(keys) == len(set(keys)) == 80
        scenarios.append({'action': action, 'phases': phases, 'width': canvas['width'], 'height': canvas['height'],
                          'groundY': canvas['height'] - canvas['pivot_px'][1]})
        policies = []
        for path in sorted((folder / 'execution_policies').glob('*/attempt.json')):
            value = read(path)
            if any(value['phase_begin'] <= phase < value.get('phase_end', value['phase_begin']) for phase in phases):
                assert value['core_producer'] == CORE and value['python_hash_seed'] == '0'
                for name, digest in value['source_files'].items():
                    raw = subprocess.check_output(['git', '-C', str(ROOT), 'show', value['source_commit'] + ':' + name])
                    assert hashlib.sha256(raw).hexdigest() == digest
                policies.append({'file': pin(path), 'phase_begin': value['phase_begin'], 'phase_end': value['phase_end'],
                                 'source': value['source_commit']})
        assert all(any(v['phase_begin'] <= phase < v['phase_end'] for v in policies) for phase in phases)
        provenance.append({'action': action, 'recipe': pin(folder / 'recipe.json'), 'progress': pin(folder / 'progress.json'), 'policies': policies})
        for phase in phases:
            for face in range(8):
                for key in keys:
                    data = folder / (key + ('.bin' if closed else '.bin.partial'))
                    index = folder / (key + ('.bin.idx' if closed else '.idx.partial'))
                    value = packet(data, index, phase * 8 + face, closed=closed)
                    name = action + f'_p{phase}_f{face}_' + key + ('.csh' if value[:4] == b'CSH1' else '.cly')
                    (output / name).write_bytes(value)
                    rows.append({'action': action, 'phase': phase, 'face': face, 'part': key, 'file': name,
                                 'bytes': len(value), 'sha256': hashlib.sha256(value).hexdigest()})
    assert len(rows) == 1920
    result = {'schema': 'cat-low-memory-packets/1', 'directory': str(output.resolve()), 'scenarios': scenarios,
              'packets': rows, 'baseline': 'Retained frozen826 packets; no baseline rerender', 'core': CORE, 'provenance': provenance}
    save(evidence / 'manifest.json', result)
    assert protected(bank) == before, 'Completed work changed during reference extraction'
    print(json.dumps({'packets': len(rows), 'bytes': sum(v['bytes'] for v in rows), 'manifest': pin(evidence / 'manifest.json')}), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bank', required=True)
    parser.add_argument('--out')
    parser.add_argument('--evidence', required=True)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    bank, evidence = Path(args.bank).resolve(), Path(args.evidence).resolve()
    if args.verify:
        assert protected(bank) == read(evidence / 'completed_work_before.json'), 'Completed/checkpointed work changed'
        print('PASS exact completed/checkpointed file preservation')
    else:
        assert args.out
        extract(bank, Path(args.out).resolve(), evidence)


if __name__ == '__main__':
    main()
